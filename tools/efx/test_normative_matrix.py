"""Regression tests for the consolidated EFX candidate matrix."""
import copy
import json
import unittest

from tools.efx.normative_matrix import ROOT, diagnostics, load_matrix


class NormativeMatrixTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.matrix, _ = load_matrix(ROOT)
        cls.master = json.loads((ROOT / 'planning/p.m.master-plan.plan.json').read_text(encoding='utf-8'))

    def test_candidate_matrix_preserves_full_crosswalk_and_population(self):
        matrix = self.matrix
        self.assertEqual(diagnostics(matrix, self.master), [])
        self.assertEqual(len(matrix['pilots']), 137)
        self.assertEqual(len(matrix['control_catalog']), 40)
        self.assertEqual(sum(row['dimension'] == 'horizontal' for row in matrix['layer_crosswalk']), 16)
        self.assertEqual(sum(row['dimension'] == 'vertical' for row in matrix['layer_crosswalk']), 12)
        self.assertEqual(len({ref for row in matrix['layer_crosswalk'] for ref in row['execution_refs']}), 97)

    def test_certification_promotion_is_rejected(self):
        matrix = copy.deepcopy(self.matrix)
        matrix['control_catalog'][0]['certified'] = True
        self.assertIn('CONTROL_CERTIFIED:CORE-01', diagnostics(matrix, self.master))

    def test_missing_execution_link_is_rejected(self):
        matrix = copy.deepcopy(self.matrix)
        matrix['layer_crosswalk'][0]['execution_refs'].pop()
        self.assertIn('EXEC_CROSSWALK_DRIFT:' + matrix['layer_crosswalk'][0]['id'],
                      diagnostics(matrix, self.master))


if __name__ == '__main__':
    unittest.main()
