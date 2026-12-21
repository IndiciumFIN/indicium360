import importlib.util
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("validator", ROOT / "tools/normalizacao/validate_register.py")
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

class Tests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((ROOT / "gestao/normalizacao/register/baseline.v0.6.0.json").read_text(encoding="utf-8"))
    def test_baseline(self):
        self.assertEqual(mod.validate(self.data), [])
    def test_duplicate(self):
        self.data["artifacts"][1]["artifact_id"] = self.data["artifacts"][0]["artifact_id"]
        self.assertTrue(mod.validate(self.data))
    def test_hash(self):
        self.data["artifacts"][0]["git_blob_sha"] = "invalid"
        self.assertTrue(mod.validate(self.data))
    def test_count(self):
        self.data["artifacts"].pop()
        self.assertTrue(mod.validate(self.data))
    def test_certification(self):
        self.data["artifacts"][0]["certification_status"] = "CERTIFICADO"
        self.assertTrue(mod.validate(self.data))

if __name__ == "__main__":
    unittest.main()
