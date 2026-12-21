import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"/"normalizacao"))
from regression import assess

class RegressionTests(unittest.TestCase):
    def report(self,status):
        return dict(commit="fixture",run_id="fixture",tests=[dict(id="T1",status=status)])
    def test_pass(self):
        self.assertEqual(assess(self.report("PASS"),self.report("PASS"),["T1"])["status"],"PASS_REPORTED_TESTS")
    def test_regression(self):
        self.assertEqual(assess(self.report("PASS"),self.report("FAIL"),["T1"])["regressions"],["T1"])
    def test_missing(self):
        h=self.report("PASS");h["tests"]=[]
        self.assertEqual(assess(self.report("PASS"),h,["T1"])["status"],"HOLD")
    def test_empty_universe(self):
        self.assertEqual(assess(self.report("PASS"),self.report("PASS"),[])["status"],"HOLD")
    def test_baseline_failure(self):
        self.assertEqual(assess(self.report("FAIL"),self.report("PASS"),["T1"])["status"],"HOLD")

if __name__=="__main__":
    unittest.main()
