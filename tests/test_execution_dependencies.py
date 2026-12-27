import unittest
from tools.execution.orchestrator import dependency_diagnostics

class DependencyTests(unittest.TestCase):
    def test_historical_reference(self):
        result = dependency_diagnostics({"entries":[{"id":"a","status":"MERGED"}]},
            {"items":[{"id":"b","status":"PARCIAL","dependencies":["a"]}]})
        self.assertFalse(result["unresolved"])
        self.assertEqual(len(result["active"]),1)
    def test_cycle_and_missing(self):
        result = dependency_diagnostics({"entries":[]},{"items":[
            {"id":"a","status":"PARCIAL","dependencies":["b"]},
            {"id":"b","status":"PLANEJADO","dependencies":["a","missing"]}]})
        self.assertTrue(result["cycles"])
        self.assertEqual(result["unresolved"],[["b","missing"]])

    def test_shadow_impact_follows_dependents_only(self):
        from tools.execution.orchestrator import downstream_impact
        self.assertEqual(downstream_impact({'a': [], 'b': ['a'], 'c': ['b']}, ['a']), ['a', 'b', 'c'])
        self.assertEqual(downstream_impact({'a': [], 'b': ['a'], 'c': []}, ['c']), ['c'])
