import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"/"normalizacao"))
from lifecycle import transition

class LifecycleTests(unittest.TestCase):
    def setUp(self):
        self.sha="a"*40
        self.record=dict(state="CANDIDATE_ONLY",head_sha=self.sha)
        self.evidence=dict(head_sha=self.sha,activity_id="AUT-26.13",issue=5,pr=7)
    def test_start(self):
        self.assertEqual(transition(self.record,"IN_VALIDATION",self.evidence)["state"],"IN_VALIDATION")
    def test_skip(self):
        with self.assertRaises(ValueError): transition(self.record,"APPROVED",self.evidence)
    def test_stale(self):
        with self.assertRaises(ValueError): transition(self.record,"IN_VALIDATION",{**self.evidence,"head_sha":"b"*40})
    def test_missing_pr(self):
        with self.assertRaises(ValueError): transition(self.record,"IN_VALIDATION",{**self.evidence,"pr":None})
    def test_failed_validation(self):
        with self.assertRaises(ValueError): transition({**self.record,"state":"IN_VALIDATION"},"VALIDATED",{**self.evidence,"integrity_run":1,"regression_run":2,"result":"FAIL"})
    def test_hold_reason(self):
        with self.assertRaises(ValueError): transition({**self.record,"state":"IN_VALIDATION"},"HOLD",self.evidence)

if __name__=="__main__":
    unittest.main()
