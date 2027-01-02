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
        self.assertEqual(sum(criteria['by_status'].values()), criteria['observed'])
        self.assertGreater(criteria['observed'], 0)
        self.assertLessEqual(criteria['closable_now'], criteria['observed'])
        self.assertEqual(sum(criteria['open_by_route_mode'].values()), criteria['observed'] - criteria['closable_now'])
        self.assertEqual(criteria['stagnant'], criteria['closable_now'] == 0 and criteria['by_status'].get('APROVADO', 0) == 0)
        gates = criteria['chk_gates']
        self.assertEqual(gates['gates'], criteria['observed'])
        self.assertLessEqual(gates['closed'], gates['gates'])
        self.assertLessEqual(gates['certified_executions'] * 13, gates['closed'] if gates['certified_executions'] else gates['gates'])
        self.assertEqual(gates['ledger_writes_due'], gates['closed'])
        self.assertEqual(len(modules['modules']), 12)
        self.assertEqual(modules['certified_count'], sum(row['certified'] for row in modules['modules']))
        self.assertEqual(modules['pending_count'], sum(bool(row['blockers']) for row in modules['modules']))
        self.assertTrue(all(row['certified'] is (not row['blockers']) for row in modules['modules']))
        self.assertTrue(integration['bytes_match_tree'])
        self.assertEqual(integration['interface_verified'], 0)
        self.assertEqual(integration['publication'], 'DISABLED')
        self.assertGreater(integration['interfaces'], 0)
        self.assertFalse(document['formal_closure'] or document['certified']
                         or document['publication_authorized'])

    def test_the_77_proposals_are_not_an_approval(self):
        import json
        packet = json.loads((ROOT / 'audit/semantics/pendencias-077.proposta.json').read_text(encoding='utf-8'))
        self.assertEqual(len(packet['rows']), 77)
        self.assertFalse(packet['approved'] or packet['formal_closure'] or packet['writes_ledger'])
        self.assertTrue(all(row['decisao_oficial'] is None and row['decisao_proposta'] for row in packet['rows']))
