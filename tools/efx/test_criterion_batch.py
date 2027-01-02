"""The reusable batch runs, stays unapproved, and refuses a forged pass."""
import unittest
from pathlib import Path

from tools.efx.criterion_batch import AUTOMATED, approval_request, execute, summary
from tools.efx.criterion_templates import validate_instance

ROOT = Path(__file__).resolve().parents[2]


class CriterionBatchTests(unittest.TestCase):
    def test_templates_are_submitted_and_the_batch_does_not_approve(self):
        request = approval_request(ROOT)
        self.assertEqual(request['status'], 'PENDING_TEMPLATE_APPROVAL')
        self.assertFalse(request['approved'] or request['batch_execution_authorized'])
        self.assertIsNone(request['decision'])
        report = summary(ROOT)
        self.assertEqual(report['instances'], 1164)
        self.assertEqual(report['automated'], 97 * len(AUTOMATED))
        self.assertEqual(report['awaiting_person'], 97 * 3)
        self.assertEqual(report['accepted'], 0)
        self.assertEqual(report['successful_ci_runs'], 0)
        self.assertFalse(report['formal_closure'] or report['writes_ledger'])

    def test_each_instance_is_held_and_a_pass_is_refused(self):
        rows = execute(ROOT)['instances']
        bound = next(row for row in rows if row['artifact_refs'])
        self.assertEqual(bound['criterion'], 'CHK-03')
        self.assertEqual(bound['result'], 'HOLD')
        self.assertFalse(any(row['accepted'] or row['result'] != 'HOLD' for row in rows))
        with self.assertRaises(ValueError):
            validate_instance({'criterion': 'CHK-07', 'result': 'PASS', 'status': 'PENDENTE'})
