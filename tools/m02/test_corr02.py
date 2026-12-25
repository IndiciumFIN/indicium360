import unittest
import test_artifact_classification as fixture_module
from artifact_classification import classify
from branch_census import parse
class BudgetTests(unittest.TestCase):
    def setUp(self):
        self.fixture=fixture_module.Tests('test_same'); self.fixture.setUp(); self.addCleanup(self.fixture.doCleanups)
    def test_individual_limit(self):
        f=self.fixture
        with self.assertRaisesRegex(ValueError,'HOLD_BLOB_SIZE_LIMIT'): classify(f.p,f.a,f.b,max_blob_bytes=1)
    def test_total_limit(self):
        f=self.fixture
        with self.assertRaisesRegex(ValueError,'HOLD_CLASSIFICATION_BUDGET'): classify(f.p,f.a,f.b,max_total_bytes=5)
    def test_invalid_budget(self):
        f=self.fixture
        with self.assertRaisesRegex(ValueError,'INVALID_BUDGET'): classify(f.p,f.a,f.b,max_blob_bytes=True)
    def test_deduplicated_budget(self):
        f=self.fixture
        self.assertEqual(classify(f.p,f.a,f.a,max_total_bytes=22)['target_count'],5)
class RefTests(unittest.TestCase):
    def test_zero(self):
        with self.assertRaisesRegex(ValueError,'INVALID_REF_IDENTITY'): parse('0'*40+'\trefs/heads/main')
    def test_invalid_ref(self):
        with self.assertRaisesRegex(ValueError,'INVALID_REF_IDENTITY'): parse('a'*40+'\trefs/heads/main\n'+'b'*40+'\trefs/heads/a..b')
