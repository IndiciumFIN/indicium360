"""The three open gates stay unclosed, and their blockers stay explicit."""
import unittest

from tools.efx.pending_gates import build_pending_gates
from tools.program.program_run import ROOT, git


class PendingGateTests(unittest.TestCase):
    def test_three_gates_are_measured_and_not_closed(self):
        head = git(ROOT, 'rev-parse', 'HEAD')[1].strip()
        document = build_pending_gates(ROOT, head)
        criteria = document['criterion_closure']
        modules = document['module_certification']
        integration = document['operational_integration']
        self.assertEqual(criteria['observed'], 1261)
        self.assertEqual(criteria['closable_now'], 0)
        self.assertEqual(criteria['by_status'], {'PARCIAL': 72, 'PENDENTE': 1189})
        self.assertEqual(criteria['open_by_route_mode'],
                         {'AUTOMATED_CANDIDATE': 970, 'HUMAN_ASSISTED': 194, 'HUMAN_REQUIRED': 97})
        self.assertTrue(criteria['stagnant'])
        self.assertEqual(criteria['chk_gates'],
                         {'gates': 1261, 'closed': 0, 'certified_executions': 0, 'ledger_writes_due': 0})
        self.assertEqual(len(modules['modules']), 12)
        self.assertEqual(modules['certified_count'], 0)
        self.assertEqual(modules['pending_count'], 12)
        self.assertTrue(all(row['certified'] is False and row['blockers'] == [
            'CERTIFIED_FLAG_FALSE', 'INDIVIDUALIZATION_PENDING'] for row in modules['modules']))
        self.assertTrue(integration['bytes_match_tree'])
        self.assertEqual(integration['interface_verified'], 0)
        self.assertEqual(integration['publication'], 'DISABLED')
        self.assertGreater(integration['interfaces'], 0)
        self.assertFalse(document['formal_closure'] or document['certified']
                         or document['publication_authorized'])
