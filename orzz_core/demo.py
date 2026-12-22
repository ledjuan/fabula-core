"""Reusable, offline, manifest-configured fixture adapters (no AI inference)."""
import json
from .contracts import Verdict
from .checks import Check
from .engine import Registry

class DemoProducer:
    def produce(self, request):
        envelope = json.loads(request.context_json)
        context = envelope["context"]
        if "projection" in context:
            spec = context["projection"]
            source = envelope["dependencies"][spec["dependency"]]
            values = [source[key] for key in spec["keys"]]
            if not all(isinstance(value,str) for value in values):
                raise ValueError("projection requires string fields")
            return {spec["output"]: " ".join(values) + spec.get("suffix","")}
        candidates = context["fixture_candidates"]
        if not isinstance(candidates,list) or not candidates:
            raise ValueError("fixture candidates must be nonempty")
        if request.attempt > 1 and not request.feedback:
            raise ValueError("correction requires feedback")
        return candidates[min(request.attempt-1,len(candidates)-1)]

class FixtureReviewer:
    def __init__(self, role):
        self.role = role
    def review(self, request):
        artifact = json.loads(request.artifact_json)
        context = json.loads(request.context_json)["context"]
        criteria = context["review_checks"][self.role]
        if not isinstance(criteria,list) or not criteria:
            return Verdict(False,"no configured review criteria")
        outcomes = [Check(c["id"],tuple(c["path"]),c["op"],c.get("expected")).evaluate(artifact)
                    for c in criteria]
        return Verdict(all(o["passed"] for o in outcomes),
                       "; ".join(f"{o['id']}: {o['reason']}" for o in outcomes))

def registry():
    return (Registry().add("builder", DemoProducer())
            .add("technical", FixtureReviewer("technical"))
            .add("recipient", FixtureReviewer("recipient")))
