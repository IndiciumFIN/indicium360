import copy
import json
import unittest
from pathlib import Path
from validators.validate_registers import validate
from validators.register_versions import latest

ROOT = Path(__file__).resolve().parents[1]
def load(p):
    return json.loads((ROOT / p).read_text(encoding="utf-8"))

class RegisterTests(unittest.TestCase):
    def setUp(self):
        self.i = load("MAIN-INVENTORY.json")
        self.s = load(latest(ROOT, "artifact-work-status"))
        self.p = load(latest(ROOT, "pilot-registry"))
    def check(self, prefix):
        self.assertTrue(any(e.startswith(prefix) for e in validate(self.i,self.s,self.p)))
    def test_baseline(self):
        self.assertEqual(validate(self.i,self.s,self.p), [])
    def test_duplicate_path(self):
        self.s["artifacts"].append(copy.deepcopy(self.s["artifacts"][0]))
        self.check("DUPLICATE_PATH")
    def test_duplicate_pilot(self):
        self.p["pilots"].append(copy.deepcopy(self.p["pilots"][0]))
        self.check("DUPLICATE_PILOT")
    def test_hash(self):
        self.s["artifacts"][0]["blob_sha"]="invalid"
        self.check("INVENTORY_MISMATCH")
    def test_missing_file(self):
        self.s["artifacts"].pop()
        self.check("INVENTORY_MISMATCH")
    def test_source(self):
        self.s["source_commit"]="invalid"
        self.check("SOURCE_COMMIT_MISMATCH")
    def test_pilot(self):
        self.s["artifacts"][0]["pilot_ref"]="unknown"
        self.check("PILOT_MISMATCH")
    def test_stage(self):
        self.s["artifacts"][0]["stages"].pop("inventory")
        self.check("STAGE_MISMATCH")
    def test_approval(self):
        self.s["artifacts"][0]["stages"]["human_approval"]="DONE"
        self.check("APPROVAL_NOT_SUPPORTED")
    def test_pilot_approval(self):
        self.p["pilots"][0]["approval"]="APPROVED"
        self.check("APPROVAL_NOT_SUPPORTED")
    def test_count(self):
        self.p["pilots"][0]["source_count"]+=1
        self.check("COUNT_MISMATCH")

if __name__ == "__main__":
    unittest.main()
