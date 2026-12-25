import unittest
from unittest.mock import patch
import test_m02_pipeline
from m02_pipeline import diagnose
class Corr06(unittest.TestCase):
    def setUp(self):
        self.fixture=test_m02_pipeline.PipelineTests(); self.fixture.setUp(); self.addCleanup(self.fixture.doCleanups)
    def test_release_hold(self):
        r=self.fixture.check(); self.assertFalse(r['l12_release_authorized']); self.assertIn('SPECIALIZED_VALIDATORS_INCOMPLETE',r['development_holds'])
    def test_tag_change(self):
        with patch('m02_pipeline.tags',side_effect=[{}, {'refs/tags/new':'a'*40}]):
            with self.assertRaisesRegex(ValueError,'REMOTE_CHANGED'): self.fixture.check()
    def test_tags_reported(self):
        self.fixture.git('tag','v1'); r=self.fixture.check(); self.assertIn('refs/tags/v1',r['visible_tags'])
