import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from tools.efx import __main__ as engine


class EngineTests(unittest.TestCase):
    def test_layers(self):
        rows = [{'id': k, 'dependencies': list(v)} for k, v in
                [('A', ''), ('B', 'A'), ('C', 'A'), ('D', 'BC')]]
        self.assertEqual(engine.waves(rows), [['A'], ['B', 'C'], ['D']])
        with self.assertRaises(ValueError):
            engine.waves(rows + rows)
        rows[0]['dependencies'] = ['D']
        with self.assertRaises(ValueError):
            engine.waves(rows)

    def test_pinned_branches(self):
        base = dict(target='ChuchuBeleza', target_commit='c')
        report = dict(base, branches={'main': 'a', 'test': 'b', 'ChuchuBeleza': 'c'})
        history = dict(base, branch_count=3, comparisons=[
            dict(base, branch=n, source_commit=s, source_only=['shared'])
            for n, s in [('main', 'a'), ('test', 'b')]])
        self.assertEqual(engine.branch_summary(report, history, 'c')['distinct_source_commits'], 1)
        history['comparisons'][0]['source_commit'] = 'stale'
        with self.assertRaises(ValueError):
            engine.branch_summary(report, history, 'c')
        history['comparisons'].pop()
        with self.assertRaises(ValueError):
            engine.branch_summary(report, history, 'c')

    @patch('tools.efx.__main__.time.sleep')
    def test_selective_retry(self, sleep):
        self.assertEqual(engine.retry_read(Mock(side_effect=[TimeoutError(), 3])), 3)
        reader = Mock(side_effect=TimeoutError)
        with self.assertRaises(TimeoutError):
            engine.retry_read(reader)
        self.assertEqual(reader.call_count, 3)
        reader = Mock(side_effect=ValueError)
        with self.assertRaises(ValueError):
            engine.retry_read(reader)
        self.assertEqual(reader.call_count, 1)

    def test_resume(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            calls = []
            def run(phase):
                calls.append(phase)
                for name in engine.OUTPUTS[phase]:
                    engine.save(root / (name + '.json'), {})
            actions = {p: lambda p=p: run(p) for p in engine.PHASES}
            def resume(sha):
                engine.pipeline(root, {'sha': sha}, actions, 'finalize', True)
            resume('a')
            calls.clear()
            resume('a')
            self.assertFalse(calls)
            (root / 'deterministic-execution-queue.json').write_text('changed')
            resume('a')
            self.assertEqual(calls, list(engine.PHASES[2:]))
            calls.clear()
            resume('b')
            self.assertEqual(calls, list(engine.PHASES))

    def test_failed_phase_never_cached(self):
        with tempfile.TemporaryDirectory() as directory:
            action = Mock(side_effect=ValueError)
            for _ in range(2):
                with self.assertRaises(ValueError):
                    engine.pipeline(Path(directory), {}, {'audit': action}, 'audit', True)
            self.assertEqual(action.call_count, 2)
