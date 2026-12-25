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
