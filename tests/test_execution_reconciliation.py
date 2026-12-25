import unittest
from tools.execution.orchestrator import reconciliation_diagnostics, candidate_remaining_patch

class ReconciliationTests(unittest.TestCase):
    def test_guarded_patch(self):
        plan = {"remaining": 5, "items": [{"id":"EXEC-000001","status":"PARCIAL"}]}
        d = reconciliation_diagnostics({"version":"test"}, plan)
        self.assertEqual(d["remaining_delta"], 4)
        self.assertEqual(candidate_remaining_patch(plan,d)["operations"][1]["value"],1)
        self.assertEqual(plan["remaining"],5)
        plan["remaining"] = 1
        self.assertEqual(candidate_remaining_patch(plan,reconciliation_diagnostics({"version":"test"},plan))["status"],"NO_CHANGE")

    def test_invalid_references_block_patch(self):
        plan = {"remaining": 2, "items": [{"id":"EXEC-000001","status":"PARCIAL"}],
                "document_review_queue":{"findings":[{"id":"ACH-001","candidate_refs":["UNKNOWN"]}]}}
        d = reconciliation_diagnostics({"version":"test"},plan)
        self.assertEqual(candidate_remaining_patch(plan,d)["status"],"HOLD_INVALID_REFERENCES")

    def test_register_candidate_guard(self):
        import json
        from tools.execution.orchestrator import validate_register_candidate, digest_bytes
        raw = json.dumps({"active_execution_plan":{"version":"old"},"history":[1]}).encode()
        p = {"path":"planning/p.m.master-plan.plan.json","input_sha256":digest_bytes(raw),
             "operations":[{"op":"test","path":"/active_execution_plan/version","value":"old"},
                           {"op":"replace","path":"/active_execution_plan/version","value":"new"}]}
        result = validate_register_candidate(raw,p)
        self.assertEqual(result["active_execution_plan"]["version"],"new")
        self.assertEqual(result["history"],[1])
        with self.assertRaisesRegex(ValueError,"STALE_INPUT"):
            validate_register_candidate(raw+b" ",p)
        p["operations"] = [{"op":"add","path":"/history/x","value":1}]
        with self.assertRaisesRegex(ValueError,"UNAUTHORIZED_FIELD"):
            validate_register_candidate(raw,p)
