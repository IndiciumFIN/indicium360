"""Reusable CHK templates stay unexecuted, and CI already runs the validator."""
import unittest
from pathlib import Path

from tools.efx.criterion_templates import REUSABLE, check, validate_instance
from tools.program.program_run import ROOT


class CriterionTemplateTests(unittest.TestCase):
    def test_twelve_templates_match_the_routes_and_do_not_approve(self):
        report = check(ROOT)
        self.assertEqual(report['templates'], 12)
        self.assertEqual(list(REUSABLE), ['CHK-%02d' % number for number in range(1, 13)])
        self.assertFalse(report['batch_execution_authorized'] or report['formal_closure'] or report['writes_ledger'])
        held = validate_instance({'criterion': 'CHK-02', 'result': 'HOLD', 'status': 'PENDENTE'})
        self.assertFalse(held['accepted'])
        self.assertEqual(held['status'], 'HOLD_UNTIL_BATCH')
        recorded = validate_instance({'criterion': 'CHK-03', 'result': 'HOLD', 'status': 'APROVADO'})
        self.assertFalse(recorded['accepted'] or recorded['formal_closure'] or recorded['writes_ledger'])

    def test_ci_discovers_this_module_without_a_new_workflow(self):
        workflow = (ROOT / '.github/workflows/efx-m02.yml').read_text(encoding='utf-8')
        self.assertIn('python3 -B -m tools.efx --governance', workflow)
        self.assertIn("python3 -B -m unittest discover -s tools/efx -p 'test_*.py'", workflow)
        self.assertTrue(Path(__file__).name.startswith('test_'))
        for row in ({'criterion': 'CHK-13'}, {'criterion': 'CHK-07', 'result': 'PASS'},
                    {'criterion': 'CHK-01', 'formal_closure': True}):
            with self.assertRaises(ValueError):
                validate_instance(row)
