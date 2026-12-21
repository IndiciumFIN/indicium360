import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"/"normalizacao"))
from validate_git_policy import validate

class PolicyTests(unittest.TestCase):
    def setUp(self):
        self.data=dict(project="EFX",authority="main",branches=[dict(name="auto/efx/test",prs=[7],activity_id="AUT-23.07",issue=5)],prs=[dict(number=7,head="auto/efx/test",base="main",state="open")],issues=[dict(number=5)],candidate_assessments=[])
    def test_valid(self):
        self.assertEqual(validate(self.data),[])
    def test_missing_pr(self):
        self.data["prs"]=[]
        self.assertTrue(validate(self.data))
    def test_missing_issue(self):
        self.data["issues"]=[]
        self.assertTrue(validate(self.data))
    def test_cross_project(self):
        self.data["prs"][0]["base"]="indicium360"
        self.assertTrue(validate(self.data))
    def test_regression(self):
        self.data["candidate_assessments"]=[dict(branch="auto/efx/test",ahead=1,status="APPROVED")]
        self.assertTrue(validate(self.data))

if __name__=="__main__":
    unittest.main()
