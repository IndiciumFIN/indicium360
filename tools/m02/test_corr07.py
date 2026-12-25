import unittest
import test_m02_pipeline
from selective_plan import digest
class Corr07(unittest.TestCase):
    def setUp(self):
        self.fixture=test_m02_pipeline.PipelineTests(); self.fixture.setUp(); self.addCleanup(self.fixture.doCleanups)
    def test_global_limit(self):
        with self.assertRaisesRegex(ValueError,'HOLD_GLOBAL_BLOB_BUDGET'): self.fixture.check(max_global_blob_bytes=6)
    def test_reset_and_digest(self):
        with self.assertRaises(ValueError): self.fixture.check(max_global_blob_bytes=1)
        r=self.fixture.check(); self.assertGreater(r['blob_budget']['reserved'],6); self.assertEqual(r.pop('sha256'),digest(r))
    def test_invalid(self):
        with self.assertRaisesRegex(ValueError,'INVALID_GLOBAL_BUDGET'): self.fixture.check(max_global_blob_bytes=True)
