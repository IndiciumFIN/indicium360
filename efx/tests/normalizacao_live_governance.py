import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools/normalizacao"))
from git_state import reconcile
from validate_git_policy import validate

class LiveGovernanceTests(unittest.TestCase):
    def fixture(self):
        b={"name":"auto/efx/test","activity_id":"A-1","issue":8,"prs":[9]}
        p={"number":9,"head":b["name"],"head_sha":"a","base":"main","state":"open"}
        old={"project":"EFX","authority":"main","branches":[b],"prs":[p],"issues":[{"number":8}]}
        live={"branches":[{"name":b["name"],"head_sha":"a"}],"prs":[p],"issues":[{"number":8}]}
        return old,live
    def test_live_valid(self):
        old,live=self.fixture()
        self.assertEqual(validate(reconcile(old,live)),[])
    def test_closed_pr(self):
        old,live=self.fixture()
        live["prs"][0]["state"]="closed"
        self.assertTrue(validate(reconcile(old,live)))
    def test_changed_head(self):
        old,live=self.fixture()
        live["branches"][0]["head_sha"]="b"
        self.assertTrue(validate(reconcile(old,live)))
    def test_unknown_branch(self):
        old,live=self.fixture()
        live["branches"].append({"name":"auto/efx/orphan","head_sha":"b"})
        self.assertTrue(validate(reconcile(old,live)))
