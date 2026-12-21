import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools" / "normalizacao"))
from check_inventory import reconcile

class InventoryTests(unittest.TestCase):
    def setUp(self):
        self.row = dict(path='a.txt', mode='100644', type='blob', blob_sha='a'*40)
        self.snapshot = dict(count=1, artifacts=[self.row])
        self.entry = b'100644 blob '+b'a'*40+b'\ta.txt'
    def test_exact(self):
        r = reconcile(self.snapshot, [self.entry, b''])
        self.assertEqual((r['missing'],r['extra'],r['changed'],r['count_mismatch']),([],[],[],False))
    def test_missing(self):
        self.assertEqual(reconcile(dict(count=0,artifacts=[]),[self.entry])['missing'],['a.txt'])
    def test_extra(self):
        self.assertEqual(reconcile(self.snapshot,[])['extra'],['a.txt'])
    def test_changed(self):
        self.assertEqual(reconcile(self.snapshot,[self.entry.replace(b'100644',b'100755')])['changed'],['a.txt'])
    def test_count(self):
        self.snapshot['count']=2
        self.assertTrue(reconcile(self.snapshot,[self.entry])['count_mismatch'])
    def test_duplicate(self):
        self.snapshot['artifacts'].append(self.row)
        with self.assertRaises(ValueError):
            reconcile(self.snapshot,[self.entry])
if __name__ == '__main__':
    unittest.main()
