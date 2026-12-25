import unittest
from program_run import rows_by_id

class ActivePlanIntegrityTests(unittest.TestCase):
    def test_historical_plan_does_not_leak(self):
        direct, active = rows_by_id({'entries': [
            {'id': 'EXEC-000001', 'completion_plan': {'items': [{'id': 'EXEC-000002'}]}},
            {'id': 'EXEC-000003', 'completion_plan': {'items': [{'id': 'EXEC-000004'}]}}
        ]})
        self.assertEqual(set(active), {'EXEC-000004'})
        self.assertEqual(len(direct), 2)

    def test_duplicate_direct_rejected(self):
        with self.assertRaises(ValueError):
            rows_by_id({'entries': [{'id': 'x'}, {'id': 'x'}]})

    def test_duplicate_active_rejected(self):
        with self.assertRaises(ValueError):
            rows_by_id({'entries': [{'id': 'x', 'completion_plan': {'items': [{'id': 'y'}, {'id': 'y'}]}}]})

    def test_missing_plan_rejected(self):
        with self.assertRaises(ValueError):
            rows_by_id({'entries': [{'id': 'x'}]})
