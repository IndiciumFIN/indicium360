import json
import unittest
from validators.inventory_checkpoints import inventory_fingerprints

class InventoryCheckpointTests(unittest.TestCase):
    def setUp(self):
        self.i={"entries":[{"path":"a.py","sha":"abc","type":"blob"}]}
        self.s={"artifacts":[{"path":"a.py","blob_sha":"abc"}]}
        self.raw=json.dumps(self.i).encode()
    def test_deterministic(self):
        self.assertEqual(inventory_fingerprints(self.i,self.s,self.raw),inventory_fingerprints(self.i,self.s,self.raw))
    def test_missing(self):
        self.s["artifacts"]=[]
        with self.assertRaises(ValueError): inventory_fingerprints(self.i,self.s,self.raw)
    def test_duplicate(self):
        self.s["artifacts"]*=2
        with self.assertRaises(ValueError): inventory_fingerprints(self.i,self.s,self.raw)
    def test_changed_blob(self):
        self.s["artifacts"][0]["blob_sha"]="different"
        with self.assertRaises(ValueError): inventory_fingerprints(self.i,self.s,self.raw)
    def test_changed_document(self):
        self.assertNotEqual(inventory_fingerprints(self.i,self.s,self.raw),inventory_fingerprints(self.i,self.s,self.raw+b" "))
