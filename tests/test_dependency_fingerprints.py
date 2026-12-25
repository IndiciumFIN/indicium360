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
