import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools/normalizacao"))
from authorization import validate_scope, validate_remediation
class AuthorizationTests(unittest.TestCase):
    policy={"activities":{"AUD-R06":["efx/tools/kernel.py"]}}
    def test_valid(self):
        self.assertEqual(validate_scope("M01\n\nActivities: AUD-R06",{"efx/tools/kernel.py"},self.policy),[])
    def test_wrong_path(self):
        self.assertTrue(validate_scope("Activities: AUD-R06",{"efx/products/catalog.json"},self.policy))
    def test_unknown(self):
        self.assertTrue(validate_scope("Activities: AUD-R99",{"efx/tools/kernel.py"},self.policy))
    def test_missing(self):
        self.assertTrue(validate_scope("M01",{"efx/tools/kernel.py"},self.policy))

    def test_master_scope(self):
        policy = {"activities": {"AUD-R07": ["efx/master.json"], **self.policy["activities"]}}
        msg = "M02: reconcile\n\nActivities: AUD-R07, AUD-R06"
        paths = {"efx/master.json"}
        self.assertEqual(validate_remediation(msg, paths, policy, True), [])
        self.assertTrue(validate_remediation(msg, paths, policy, False))
        self.assertTrue(validate_remediation(msg, {"efx/other"}, policy, True))
        self.assertTrue(validate_remediation("M02: x\n\nActivities: AUD-R06", {"efx/tools/kernel.py"}, policy, True))
        self.assertTrue(validate_remediation(msg.replace("M02", "M03"), paths, policy, True))
