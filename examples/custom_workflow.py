"""Different domain, new adapters, same engine; run with python -m examples.custom_workflow."""
import json
from fabula_core import Registry, run, Verdict

class InventoryProducer:
    def produce(self, request):
        return {"units": 12, "sku": "demo-001"}

class CountReviewer:
    def review(self, request):
        result = json.loads(request.artifact_json)
        return Verdict(type(result.get("units")) is int and result["units"] > 0, "positive integer count")

class ReferenceReviewer:
    def review(self, request):
        result = json.loads(request.artifact_json)
        return Verdict(result.get("sku") == "demo-001", "synthetic SKU matches")

manifest = {"schema_version": 1, "tasks": [
    {"id": "inventory", "producer": "inventory", "reviewers": ["count","reference"],
     "checks": [{"id":"quantity","path":["units"],"op":"equals","expected":12},
                {"id":"sku","path":["sku"],"op":"equals","expected":"demo-001"}],
     "max_attempts": 1}
]}
if __name__ == "__main__":
    registry = Registry().add("inventory",InventoryProducer()).add("count",CountReviewer()).add("reference",ReferenceReviewer())
    report = run(manifest, registry)
    print(json.dumps(report,indent=2))
    raise SystemExit(0 if report["success"] else 2)
