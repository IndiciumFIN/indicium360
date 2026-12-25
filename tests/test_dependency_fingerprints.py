import unittest
from validators.dependency_fingerprints import fingerprint, digest_bytes

class FingerprintTests(unittest.TestCase):
    def test_order(self):
        a,b=digest_bytes(b"a"),digest_bytes(b"b")
        self.assertEqual(fingerprint("inventory",{"a":a,"b":b}),fingerprint("inventory",{"b":b,"a":a}))
    def test_change(self):
        self.assertNotEqual(fingerprint("inventory",{"a":digest_bytes(b"a")}),fingerprint("inventory",{"a":digest_bytes(b"b")}))
    def test_stage(self):
        d={"a":digest_bytes(b"a")}
        self.assertNotEqual(fingerprint("inventory",d),fingerprint("classification",d))
    def test_empty(self):
        with self.assertRaises(ValueError): fingerprint("inventory",{})
    def test_invalid(self):
        with self.assertRaises(ValueError): fingerprint("inventory",{"a":"bad"})


class CandidateManifestTests(unittest.TestCase):
    def test_changes(self):
        from validators.dependency_fingerprints import detect_changes
        a, b = digest_bytes(b"a"), digest_bytes(b"b")
        self.assertEqual(detect_changes({"gone": a, "changed": a, "same": a},
                                       {"new": b, "changed": b, "same": a}),
                         {"added": ["new"], "removed": ["gone"], "modified": ["changed"]})

    def test_invalid_manifest(self):
        from validators.dependency_fingerprints import detect_changes
        with self.assertRaises(ValueError):
            detect_changes({"bad": "invalid"}, {})

    def test_file_hash(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from validators.dependency_fingerprints import fingerprint_file
        with TemporaryDirectory() as folder:
            p = Path(folder) / "data"
            p.write_bytes(b"x" * 70000)
            self.assertEqual(fingerprint_file(p), digest_bytes(p.read_bytes()))
            with self.assertRaises(ValueError):
                fingerprint_file(Path(folder) / "missing")
