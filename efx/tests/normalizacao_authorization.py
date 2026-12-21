import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools/normalizacao"))
from authorization import validate_scope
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
