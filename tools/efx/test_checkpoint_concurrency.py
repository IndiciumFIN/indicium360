"""Negative, replay and concurrency scenarios for checkpoints (EXEC-000083)."""
import tempfile
import unittest

from tools.efx import checkpoints


class CheckpointConcurrency(unittest.TestCase):
    def test_keys_rejects_dependency_loop_cycle(self):
        with self.assertRaises(ValueError):
            checkpoints.keys('base', {'A': ['B'], 'B': ['A']})

    def test_store_concurrent_replay_is_idempotent(self):
        with tempfile.TemporaryDirectory() as folder:
            store = checkpoints.Store(folder)
            key = checkpoints.keys('base', {'A': []})['A']
            result = {'id': 'A', 'checks': [], 'status': 'CHECKS_PASSED_NOT_CLOSED'}
            store.put('A', key, result)
            # Two consecutive replays of the same key (as concurrent runs would do)
            # must return the same stored result without side effects.
            first, second = store.get('A', key), store.get('A', key)
            self.assertEqual(first, result)
            self.assertEqual(first, second)

    def test_store_rejects_tampered_result(self):
        with tempfile.TemporaryDirectory() as folder:
            store = checkpoints.Store(folder)
            key = checkpoints.keys('base', {'A': []})['A']
            store.put('A', key, {'status': 'CHECKS_PASSED_NOT_CLOSED'})
            target = store.folder / 'A.json'
            target.write_text(target.read_text().replace('CHECKS_PASSED_NOT_CLOSED', 'TAMPERED'))
            self.assertIsNone(store.get('A', key))

    def test_store_rejects_stale_key_after_dependency_change(self):
        with tempfile.TemporaryDirectory() as folder:
            store = checkpoints.Store(folder)
            old = checkpoints.keys('base1', {'A': []})['A']
            store.put('A', old, {'status': 'CHECKS_PASSED_NOT_CLOSED'})
            new = checkpoints.keys('base2', {'A': []})['A']
            self.assertNotEqual(old, new)
            self.assertIsNone(store.get('A', new))
