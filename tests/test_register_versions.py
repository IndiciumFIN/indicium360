import tempfile
import unittest
from pathlib import Path
from validators.register_versions import latest

class VersionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        (self.root / "registers").mkdir()
    def add(self, name):
        p = self.root / "registers" / name
        p.write_text("{}")
        return p
    def test_numeric_order(self):
        self.add("status.v0.9.0.json")
        expected = self.add("status.v0.10.0.json")
        self.assertEqual(latest(self.root, "status"), expected)
    def test_missing(self):
        with self.assertRaisesRegex(ValueError, "REGISTER_NOT_FOUND"):
            latest(self.root, "status")
    def test_ambiguous(self):
        self.add("status.v0.1.0.json")
        self.add("status.v0.01.0.json")
        with self.assertRaisesRegex(ValueError, "AMBIGUOUS_VERSION"):
            latest(self.root, "status")
    def test_ignore_other_names(self):
        expected = self.add("status.v0.1.0.json")
        self.add("other.v9.9.9.json")
        self.add("status.v9.9.9.json.bak")
        self.assertEqual(latest(self.root, "status"), expected)
