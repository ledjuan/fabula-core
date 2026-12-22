"""Validate the entire workflow before any adapter runs."""
from dataclasses import dataclass
from typing import Any
from .checks import Check
from .contracts import canonical

@dataclass(frozen=True)
class Task:
    id: str
    producer: str
    reviewers: tuple[str, ...]
    requires: tuple[str, ...]
    checks: tuple[Check, ...]
    max_attempts: int
    approval: bool
    context_json: str

def _name(value: Any, label: str) -> str:
    if not isinstance(value, str) or not value.strip() or len(value) > 128:
        raise ValueError(f"invalid {label}")
    return value

def _names(value: Any, label: str) -> tuple[str, ...]:
    if not isinstance(value, list):
        raise ValueError(f"{label} must be a list")
    result = tuple(_name(x, label) for x in value)
    if len(set(result)) != len(result):
        raise ValueError(f"duplicate {label}")
    return result

def _keys(data, allowed, required):
    if not isinstance(data, dict) or not required <= data.keys() or data.keys() - allowed:
        raise ValueError("invalid or unknown manifest fields")

def parse_manifest(manifest: Any) -> tuple[Task, ...]:
    _keys(manifest, {"schema_version","tasks"}, {"schema_version","tasks"})
    if type(manifest["schema_version"]) is not int or manifest["schema_version"] != 1:
        raise ValueError("unsupported schema version")
    raw = manifest["tasks"]
    if not isinstance(raw, list) or not 1 <= len(raw) <= 100:
        raise ValueError("tasks must be a nonempty list of at most 100")
    tasks = {}
    for entry in raw:
        _keys(entry, {"id","producer","reviewers","requires","checks","max_attempts","approval","context"}, {"id","producer","reviewers","checks"})
        name = _name(entry["id"], "task ID")
        producer = _name(entry["producer"], "producer")
        reviewers = _names(entry["reviewers"], "reviewer")
        if len(reviewers) < 2 or producer in reviewers:
            raise ValueError("two distinct reviewer IDs, separate from producer, are required")
        requires = _names(entry.get("requires", []), "dependency")
        attempts = entry.get("max_attempts", 2)
        approval = entry.get("approval", False)
        if type(attempts) is not int or not 1 <= attempts <= 5 or type(approval) is not bool:
            raise ValueError("invalid attempt limit or approval flag")
        checks = []
        raw_checks = entry["checks"]
        if not isinstance(raw_checks, list) or not raw_checks:
            raise ValueError("at least one measurable requirement is mandatory")
        for c in raw_checks:
            _keys(c, {"id","path","op","expected"}, {"id","path","op"})
            check_id = _name(c["id"], "check ID")
            # A path may revisit the same key at different levels.
            if not isinstance(c["path"], list) or not c["path"]:
                raise ValueError("check path must be a nonempty list")
            path = tuple(_name(p, "path component") for p in c["path"])
            op = c["op"]
            if op not in ("equals","present","nonempty"):
                raise ValueError("unknown check operation")
            if (op == "equals") != ("expected" in c):
                raise ValueError("expected is required only for equals")
            checks.append(Check(check_id, path, op, c.get("expected")))
        if len({c.id for c in checks}) != len(checks) or name in tasks:
            raise ValueError("duplicate task or check ID")
        context = entry.get("context", {})
        if not isinstance(context, dict):
            raise ValueError("context must be an object")
        tasks[name] = Task(name, producer, reviewers, requires, tuple(checks), attempts, approval, canonical(context))
    if any(dep not in tasks for t in tasks.values() for dep in t.requires):
        raise ValueError("unknown dependency")
    done = set()
    order = []
    while len(done) < len(tasks):
        ready = [t for t in tasks.values() if t.id not in done and set(t.requires) <= done]
        if not ready:
            raise ValueError("dependency cycle")
        for t in ready:
            order.append(t)
            done.add(t.id)
    return tuple(order)
