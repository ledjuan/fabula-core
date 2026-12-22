import copy
import json
from pathlib import Path
import unittest
from fabula_core import Registry, run, Verdict
from fabula_core.demo import registry
from fabula_core.checks import Check
from fabula_core.manifest import parse_manifest

ROOT = Path(__file__).resolve().parents[1]
def fixture():
    return json.loads((ROOT / "examples/workflow.json").read_text())

class Producer:
    def __init__(self, value=None, error=False):
        self.value = value
        self.error = error
        self.calls = []
    def produce(self, request):
        self.calls.append(request)
        if self.error:
            raise RuntimeError("sensitive exception omitted")
        return self.value

class Review:
    def __init__(self, passed=True, error=False, invalid=False):
        self.passed = passed
        self.error = error
        self.invalid = invalid
        self.requests = []
    def review(self, request):
        self.requests.append(request)
        if self.error:
            raise RuntimeError("sensitive error omitted")
        return None if self.invalid else Verdict(self.passed, "test observation")

def custom(producer, a=None, b=None):
    return Registry().add("builder",producer).add("technical",a or Review()).add("recipient",b or Review())

def small():
    m = fixture()
    m["tasks"] = m["tasks"][:1]
    m["tasks"][0]["checks"] = [{"id":"x","path":["x"],"op":"equals","expected":1}]
    return m

class WorkflowTests(unittest.TestCase):
    def test_demo_correction(self):
        r = run(fixture(),registry())
        self.assertTrue(r["success"])
        self.assertEqual(len(r["tasks"][0]["attempts"]),2)
        self.assertEqual(sum(not c["passed"] for c in r["tasks"][0]["attempts"][0]["checks"]),3)
        self.assertEqual(r["tasks"][1]["artifact"]["summary"], "blue orb verified")
    def test_determinism(self):
        self.assertEqual(run(fixture(),registry()),run(fixture(),registry()))
    def test_order_independent_of_listing(self):
        m=fixture();m["tasks"].reverse()
        self.assertEqual([x["task"] for x in run(m,registry())["tasks"]],["scene","summary"])
    def test_missing_dependency(self):
        m=fixture();m["tasks"][1]["requires"]=["absent"]
        with self.assertRaises(ValueError):parse_manifest(m)
    def test_cycle(self):
        m=fixture();m["tasks"][0]["requires"]=["summary"]
        with self.assertRaises(ValueError):parse_manifest(m)
    def test_duplicate_task(self):
        m=fixture();m["tasks"].append(copy.deepcopy(m["tasks"][0]))
        with self.assertRaises(ValueError):parse_manifest(m)
    def test_duplicate_check(self):
        m=small();m["tasks"][0]["checks"] *= 2
        with self.assertRaises(ValueError):parse_manifest(m)
    def test_reviewers_distinct(self):
        for roles in [["technical"],["technical","technical"],["builder","recipient"]]:
            m=small();m["tasks"][0]["reviewers"]=roles
            with self.assertRaises(ValueError):parse_manifest(m)
    def test_reject_same_instance(self):
        a=Review()
        with self.assertRaises(ValueError):Registry().add("a",a).add("b",a)
    def test_unknown_actor_before_execution(self):
        p=Producer({"x":1});m=small();m["tasks"][0]["reviewers"][1]="unknown"
        with self.assertRaises(ValueError):run(m,custom(p))
        self.assertEqual(p.calls,[])
    def test_nonpassing_requirement_blocks_dependency(self):
        m=fixture();p=Producer({"color":"red"});r=run(m,custom(p))
        self.assertFalse(r["success"])
        self.assertEqual([x["status"] for x in r["tasks"]],["failed","blocked"])
        self.assertEqual(len(p.calls),2)
        self.assertTrue(p.calls[1].feedback)
    def test_reviewer_veto(self):
        p=Producer({"x":1}); r=run(small(),custom(p,Review(False)))
        self.assertFalse(r["success"])
        self.assertEqual(r["tasks"][0]["status"],"failed")
    def test_reviewer_exception(self):
        r=run(small(),custom(Producer({"x":1}),Review(error=True)))
        self.assertFalse(r["success"])
        self.assertNotIn("sensitive error",json.dumps(r))
    def test_invalid_verdict(self):
        r=run(small(),custom(Producer({"x":1}),Review(invalid=True)))
        self.assertEqual(r["tasks"][0]["status"],"failed")
    def test_adapter_exception(self):
        r=run(small(),custom(Producer(error=True)))
        self.assertFalse(r["success"])
        self.assertNotIn("sensitive exception", json.dumps(r))
    def test_nonfinite_artifact(self):
        r=run(small(),custom(Producer({"x":float("nan")})))
        self.assertFalse(r["success"])
    def test_reviewers_same_artifact_no_prior_verdict(self):
        a,b=Review(),Review()
        self.assertTrue(run(small(),custom(Producer({"x":1}),a,b))["success"])
        self.assertEqual(a.requests,b.requests)
        self.assertFalse(hasattr(a.requests[0],"reviews"))
    def test_approval_is_candidate_bound(self):
        m=small();m["tasks"][0]["approval"]=True
        p=Producer({"x":1})
        r=run(m,custom(p));t=r["tasks"][0]
        self.assertEqual(t["status"],"awaiting_approval")
        self.assertFalse(r["success"])
        self.assertFalse(run(m,custom(p),{"scene":"0"*64})["success"])
        self.assertTrue(run(m,custom(p),{"scene":t["candidate_sha256"]})["success"])
        p.value={"x":1,"changed":True}
        self.assertFalse(run(m,custom(p),{"scene":t["candidate_sha256"]})["success"])
    def test_waiting_approval_blocks_dependency(self):
        m=fixture();m["tasks"][0]["approval"]=True
        r=run(m,registry())
        self.assertEqual([t["status"] for t in r["tasks"]],["awaiting_approval","blocked"])
    def test_manifest_changes_invalidate_approval(self):
        m=small();m["tasks"][0]["approval"]=True;p=Producer({"x":1})
        approval=run(m,custom(p))["tasks"][0]["candidate_sha256"]
        m["tasks"][0]["context"]={"revision":2}
        self.assertFalse(run(m,custom(p),{"scene":approval})["success"])
    def test_invalid_schema_or_attempt_limit(self):
        for attempts in (0,6,True,"2"):
            m=small();m["tasks"][0]["max_attempts"]=attempts
            with self.assertRaises(ValueError):parse_manifest(m)
        m=small();m["schema_version"]=True
        with self.assertRaises(ValueError):parse_manifest(m)
    def test_missing_required_fields(self):
        m=small();m["tasks"][0]["checks"][0].pop("expected")
        with self.assertRaises(ValueError):parse_manifest(m)
        m=small();m["tasks"][0]["checks"]=[]
        with self.assertRaises(ValueError):parse_manifest(m)
    def test_checks_missing_and_type_strict(self):
        c=Check("k",("x",),"equals",1)
        self.assertFalse(c.evaluate({})["passed"])
        self.assertFalse(c.evaluate({"x":True})["passed"])
        self.assertTrue(c.evaluate({"x":1})["passed"])
    def test_replicable_with_new_adapter(self):
        m=small();m["tasks"][0]["id"]="new-task";m["tasks"][0]["producer"]="another"
        r=Registry().add("another",Producer({"x":1})).add("technical",Review()).add("recipient",Review())
        self.assertTrue(run(m,r)["success"])

    def test_same_fixture_registry_reused(self):
        actors=registry()
        a=run(fixture(),actors)
        b=run(json.loads((ROOT / "examples/inventory.json").read_text()),actors)
        self.assertTrue(a["success"] and b["success"])
        self.assertEqual(b["tasks"][0]["artifact"], {"sku":"demo-002","units":8})
        self.assertEqual(len(b["tasks"][0]["attempts"]),2)

    def test_failed_checks_include_observed_and_expected(self):
        failed=run(fixture(),registry())["tasks"][0]["attempts"][0]["checks"][1]
        self.assertEqual((failed["expected"],failed["observed"]),("blue","red"))
        self.assertFalse(failed["passed"])

    def test_modified_requirement_blocks_workflow(self):
        m=fixture();m["tasks"][0]["checks"][1]["expected"]="green"
        r=run(m,registry())
        self.assertFalse(r["success"])
        self.assertEqual([x["status"] for x in r["tasks"]],["failed","blocked"])

    def test_dependency_changes_invalidate_downstream_approval(self):
        m=fixture();m["tasks"][1]["approval"]=True
        class DualProducer:
            def __init__(self):self.extra="first"
            def produce(self, request):
                if request.task_id=="scene":
                    return {"subject":"orb","color":"blue","count":1,"motion":"none","extra":self.extra}
                return {"summary":"blue orb verified"}
        p=DualProducer();actors=custom(p)
        d=run(m,actors)["tasks"][1]["candidate_sha256"]
        self.assertTrue(run(m,actors,{"summary":d})["success"])
        p.extra="second"
        self.assertEqual(run(m,actors,{"summary":d})["tasks"][1]["status"],"awaiting_approval")

    def test_malformed_approval_rejected_before_production(self):
        p=Producer({"x":1})
        with self.assertRaises(ValueError):run(small(),custom(p),{"scene":"z"*64})
        self.assertEqual(p.calls,[])

if __name__ == "__main__":
    unittest.main()
