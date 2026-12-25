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

    def test_canonical_precedence(self):
        self.add("artifact-work-status.v0.22.0.json")
        p = self.root / "registers/work-status/r.w.artifact-work-status.register.json"
        p.parent.mkdir()
        p.write_text('{"version":"0.23.0"}')
        self.assertEqual(latest(self.root, "artifact-work-status"), p)
    def test_invalid_canonical_no_fallback(self):
        self.add("artifact-work-status.v0.22.0.json")
        p = self.root / "registers/work-status/r.w.artifact-work-status.register.json"
        p.parent.mkdir()
        p.write_text('{"version":"bad"}')
        with self.assertRaisesRegex(ValueError, "INVALID_CANONICAL_VERSION"):
            latest(self.root, "artifact-work-status")

    def test_stale_canonical(self):
        self.add("artifact-work-status.v0.99.0.json")
        p = self.root / "registers/work-status/r.w.artifact-work-status.register.json"
        p.parent.mkdir()
        p.write_text('{"version":"0.23.0"}')
        with self.assertRaisesRegex(ValueError, "STALE_CANONICAL_VERSION"):
            latest(self.root, "artifact-work-status")

    def test_legacy_mismatch(self):
        p = self.add("status.v0.1.0.json")
        p.write_text('{"version":"0.2.0"}')
        with self.assertRaisesRegex(ValueError, "LEGACY_VERSION_MISMATCH"):
            latest(self.root, "status")

    def test_single_noncanonical_legacy_version(self):
        self.add("status.v0.01.0.json")
        with self.assertRaisesRegex(ValueError, "INVALID_LEGACY_VERSION"):
            latest(self.root, "status")

    def test_duplicate_keys_in_legacy_with_canonical(self):
        p = self.add("artifact-work-status.v0.22.0.json")
        p.write_text('{"version":"0.22.0","version":"0.22.0"}')
        canonical = self.root / "registers/work-status/r.w.artifact-work-status.register.json"
        canonical.parent.mkdir()
        canonical.write_text('{"version":"0.23.0"}')
        with self.assertRaisesRegex(ValueError, "DUPLICATE_JSON_KEY"):
            latest(self.root, "artifact-work-status")
