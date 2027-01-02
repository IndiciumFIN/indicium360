"""Unit and negative tests for the shared graph primitives (EXEC-000064, EXEC-000083)."""
import unittest

from tools.efx.graph import index, waves


class Graph(unittest.TestCase):
    def test_index_maps_unique_ids(self):
        rows = [{'id': 'A', 'dependencies': []}, {'id': 'B', 'dependencies': ['A']}]
        self.assertEqual(sorted(index(rows)), ['A', 'B'])

    def test_index_rejects_duplicate_ids(self):
        with self.assertRaises(ValueError):
            index([{'id': 'A'}, {'id': 'A'}])

    def test_waves_orders_by_dependencies(self):
        rows = [{'id': 'C', 'dependencies': ['B']},
                {'id': 'A', 'dependencies': []},
                {'id': 'B', 'dependencies': ['A']}]
        self.assertEqual(waves(rows), [['A'], ['B'], ['C']])

    def test_waves_is_deterministic_regardless_of_input_order(self):
        rows = [{'id': 'C', 'dependencies': ['B']},
                {'id': 'A', 'dependencies': []},
                {'id': 'B', 'dependencies': ['A']}]
        self.assertEqual(waves(rows), waves(list(reversed(rows))))

    def test_waves_rejects_dependency_loop_cycle(self):
        rows = [{'id': 'A', 'dependencies': ['B']}, {'id': 'B', 'dependencies': ['A']}]
        with self.assertRaises(ValueError):
            waves(rows)

    def test_waves_rejects_self_referencing_loop(self):
        with self.assertRaises(ValueError):
            waves([{'id': 'A', 'dependencies': ['A']}])
