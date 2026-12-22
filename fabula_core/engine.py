"""Dependency scheduler & evidence gates; no networking or shell execution."""
from dataclasses import asdict
import json
import re
from .contracts import ProduceRequest, ReviewRequest, Verdict, canonical, digest
from .manifest import parse_manifest

class Registry:
    """Explicit, in-process registration; never imports symbols from manifests."""
    def __init__(self):
        self._actors = {}

    def add(self, actor_id, adapter):
        if not isinstance(actor_id, str) or not actor_id.strip() or actor_id in self._actors:
            raise ValueError("invalid or duplicate actor ID")
        if any(adapter is other for other in self._actors.values()):
            raise ValueError("the same adapter instance cannot occupy multiple roles")
        self._actors[actor_id] = adapter
        return self

    def get(self, actor_id, method):
        adapter = self._actors.get(actor_id)
        if not callable(getattr(adapter, method, None)):
            raise ValueError(f"unregistered or incompatible actor: {actor_id}")
        return adapter

def run(manifest, registry, approvals=None):
    """Return a JSON-compatible report; exceptions from adapters fail closed.

    approvals maps task IDs to candidate binding digests, supplied by a trusted
    operator. Digest matching is not identity authentication.
    """
    tasks = parse_manifest(manifest)
    manifest_hash = digest(manifest)
    if approvals is None:
        approvals = {}
    if not isinstance(approvals, dict) or any(t not in {x.id for x in tasks}
            or not isinstance(d, str) or re.fullmatch(r"[0-9a-f]{64}",d) is None for t,d in approvals.items()):
        raise ValueError("invalid approvals map")
    for t in tasks:
        registry.get(t.producer, "produce")
        for r in t.reviewers:
            registry.get(r, "review")
    results = {}
    for task in tasks:
        entry = {"task": task.id, "status": "blocked", "attempts": []}
        results[task.id] = entry
        if any(results[d]["status"] != "complete" for d in task.requires):
            entry["reason"] = "dependency incomplete"
            continue
        deps = {d: results[d]["artifact"] for d in task.requires}
        context_json = canonical({"context": json.loads(task.context_json), "dependencies": deps,
                                  "requirements": [asdict(c) for c in task.checks]})
        feedback = ()
        for attempt in range(1, task.max_attempts + 1):
            record = {"attempt": attempt, "checks": [], "reviews": []}
            entry["attempts"].append(record)
            try:
                artifact_json = canonical(registry.get(task.producer,"produce").produce(
                    ProduceRequest(task.id, attempt, context_json, feedback)))
                artifact = json.loads(artifact_json)
                record["artifact_sha256"] = digest(artifact)
                record["checks"] = [c.evaluate(artifact) for c in task.checks]
                # Reviewers receive identical immutable JSON and no other's report.
                request = ReviewRequest(task.id, artifact_json, context_json)
                for reviewer in task.reviewers:
                    try:
                        verdict = registry.get(reviewer,"review").review(request)
                        if (not isinstance(verdict, Verdict) or type(verdict.passed) is not bool
                                or not isinstance(verdict.observation,str) or not verdict.observation.strip()):
                            raise ValueError("invalid verdict")
                        record["reviews"].append({"actor": reviewer, "passed": verdict.passed,
                                                   "observation": verdict.observation})
                    except Exception as exc:
                        record["reviews"].append({"actor": reviewer, "passed": False,
                                                   "observation": f"review failed: {type(exc).__name__}"})
            except Exception as exc:
                record["error"] = f"production/check failed: {type(exc).__name__}"
                feedback = (record["error"],)
                continue
            failed = [f"check {c['id']}: {c['reason']}" for c in record["checks"] if not c["passed"]]
            failed += [f"review {r['actor']}: {r['observation']}" for r in record["reviews"] if not r["passed"]]
            if failed:
                feedback = tuple(failed)
                continue
            binding = digest({"manifest": manifest_hash, "task": task.id,
                              "context": json.loads(context_json), "artifact": artifact})
            entry.update({"artifact": artifact, "candidate_sha256": binding})
            if task.approval and approvals.get(task.id) != binding:
                entry["status"] = "awaiting_approval"
                entry["reason"] = "exact candidate approval required"
            else:
                entry["status"] = "complete"
            break
        if entry["status"] == "blocked" and entry["attempts"]:
            entry["status"] = "failed"
            entry["reason"] = "attempt limit reached; no passing candidate"
    return {"schema_version": 1, "manifest_sha256": manifest_hash,
            "success": all(e["status"] == "complete" for e in results.values()),
            "tasks": list(results.values())}
