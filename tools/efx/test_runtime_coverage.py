import tempfile
import unittest
from pathlib import Path
from unittest import mock

from tools.efx.inventory_sync import write_all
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
        self.assertTrue(result['runtime_gate_passed'])
        self.assertIn('lib.py:used', result['executed_functions'])
        self.assertIn('lib.py:idle', result['not_observed_functions'])
        self.assertFalse(result['certified'])


    def test_missing_and_empty_suites_not_pass(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / 'tests').mkdir()
            result = measure(root, suites=('tests','absent'))
            self.assertFalse(result['runtime_gate_passed'])
            self.assertEqual(result['suite_details']['absent']['status'], 'HOLD_MISSING_SUITE')
            self.assertEqual(result['suite_details']['tests']['status'], 'FAIL_SUITE')

    def test_failing_suite_blocks_and_cli_returns_nonzero(self):
        from tools.efx.runtime_coverage import main
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / 'tests').mkdir()
            (root / 'tests/test_failure.py').write_text(
                'import unittest\nclass T(unittest.TestCase):\n    def test_fail(self): self.fail("intentional")\n')
            result = measure(root, suites=('tests',))
            self.assertFalse(result['runtime_gate_passed'])
            self.assertNotEqual(result['suite_returncodes']['tests'], 0)
            with mock.patch('tools.efx.runtime_coverage.measure', return_value=result):
                self.assertEqual(main(['--root', str(root), '--output', str(root / 'coverage.json')]), 1)


class TransactionalWriteTest(unittest.TestCase):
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
