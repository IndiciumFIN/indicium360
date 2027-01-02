import tempfile
import unittest
from pathlib import Path
from unittest import mock

from tools.efx.inventory_sync import carried_evidence, reset_changed_evidence, write_all
from tools.efx.runtime_coverage import measure


class RuntimeCoverageTest(unittest.TestCase):
    def test_only_called_functions_count_as_executed(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / 'tests').mkdir()
            (root / 'lib.py').write_text('import functools\n\n@functools.lru_cache\ndef used():\n    return 1\n\n'
                                         'def idle():\n    return 2\n', encoding='utf-8')
            (root / 'tests/test_lib.py').write_text(
                'import unittest\nfrom lib import used\n\nclass T(unittest.TestCase):\n'
                '    def test_used(self):\n        self.assertEqual(used(), 1)\n', encoding='utf-8')
            result = measure(root, suites=('tests',))
        self.assertEqual(result['suite_returncodes'], {'tests': 0})
        self.assertIn('lib.py:used', result['executed_functions'])
        self.assertIn('lib.py:idle', result['not_observed_functions'])
        self.assertFalse(result['certified'])


class TransactionalWriteTest(unittest.TestCase):
    def test_changed_artifact_or_identity_clears_stale_stage_evidence(self):
        previous = {
            'stages': {'inventory': 'DONE', 'contract': 'DONE'},
            'stage_fingerprints': {'inventory': 'old', 'contract': 'old'},
        }
        stages, fingerprints = reset_changed_evidence(
            previous,
            ['inventory', 'contract'],
            changed_blob=True,
        )
        self.assertEqual(stages, {'inventory': 'DONE', 'contract': 'PENDING'})
        self.assertEqual(fingerprints, {})

        stages, fingerprints = reset_changed_evidence(
            previous,
            ['inventory', 'contract'],
            changed_identity=True,
        )
        self.assertEqual(stages, {'inventory': 'DONE', 'contract': 'PENDING'})
        self.assertEqual(fingerprints, {})

    def test_sync_keeps_evidence_only_for_unchanged_artifacts(self):
        previous = {'evidence': [{'stage': 'classification', 'ref': 'x'}]}
        self.assertEqual(carried_evidence(previous, changed=False), previous['evidence'])
        self.assertEqual(carried_evidence(previous, changed=True), [])
        self.assertEqual(carried_evidence(None, changed=False), [])

    def test_a_failed_replace_restores_every_file(self):
        with tempfile.TemporaryDirectory() as folder:
            first, second = Path(folder, 'a.json'), Path(folder, 'b.json')
            first.write_bytes(b'old-a')
            second.write_bytes(b'old-b')
            real = Path.replace

            def failing(self, target):
                if Path(target) == second:
                    raise OSError('disk')
                return real(self, target)
            with mock.patch.object(Path, 'replace', failing), self.assertRaises(OSError):
                write_all({first: b'new-a', second: b'new-b'})
            self.assertEqual((first.read_bytes(), second.read_bytes()), (b'old-a', b'old-b'))
            self.assertEqual(sorted(p.name for p in Path(folder).iterdir()), ['a.json', 'b.json'])


if __name__ == '__main__':
    unittest.main()
