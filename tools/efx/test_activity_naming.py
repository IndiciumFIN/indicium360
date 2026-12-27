import unittest
from validators.validate_registers import validate_activity_names

class ActivityNamingTests(unittest.TestCase):
    def check(self, rows, registry=()):
        return validate_activity_names({"activities": rows}, {"activities": list(registry)}, {"entries": [{"id": "EXEC-000001"}]})

    def test_registered_exec(self):
        self.assertEqual(self.check([{"id": "EXEC-000001"}]), [])

    def test_unregistered_exec(self):
        self.assertTrue(self.check([{"id": "EXEC-000002"}]))

    def test_frozen_alias(self):
        self.assertEqual(self.check([{"id": "M01-R01", "subject": "inventory"}]), [])

    def test_new_alias(self):
        self.assertTrue(self.check([{"id": "M01-R49", "subject": "new"}]))

    def test_repurposed_alias(self):
        self.assertTrue(self.check([{"id": "M01-R01", "subject": "new"}]))

    def test_registry_new_namespace(self):
        self.assertTrue(self.check([], [{"id": "NEW-01", "title": "new"}]))

    def test_duplicate(self):
        self.assertTrue(self.check([{"id": "EXEC-000001"}] * 2))
