import json
import unittest
from pathlib import Path

from tools.efx.chk_evidence import chk03_document
from tools.program.program_run import ROOT


class ChkEvidenceTests(unittest.TestCase):
    def test_chk03_evidence_uses_only_stable_blobs(self):
        execution = {'id': 'EXEC-000075', 'owned_artifacts': [
            'tools/efx/chk_gates.py', 'registers/execution/r.e.execution-ledger.register.json']}
        document = chk03_document(execution, ROOT)
        self.assertEqual([row['path'] for row in document['artifacts']], ['tools/efx/chk_gates.py'])

    def test_a_gap_catalogue_is_not_approval_evidence(self):
        catalogue = json.loads((ROOT / 'audit/chk-evidence/gaps.json').read_text(encoding='utf-8'))
        self.assertEqual(catalogue['result'], 'GAP')
        self.assertFalse(catalogue['formal_closure'] or catalogue['writes_ledger'])
        self.assertTrue(catalogue['rows'])
        self.assertTrue(all(row['verdict'] != 'SEMANTIC_OK' for row in catalogue['rows']))
        ledger = json.loads((ROOT / 'registers/execution/r.e.execution-ledger.register.json').read_text(encoding='utf-8'))

        def visit(node):
            if isinstance(node, dict) and isinstance(node.get('formal_closure_check'), dict):
                for row in node['formal_closure_check'].get('criteria') or []:
                    if row.get('status') == 'APROVADO':
                        self.assertFalse(any('gaps.json' in ref for ref in row.get('evidence') or []))
            if isinstance(node, dict):
                for value in node.values():
                    visit(value)
            elif isinstance(node, list):
                for value in node:
                    visit(value)
        visit(ledger)

    def test_the_two_missing_chk03_gates_now_cite_their_own_manifest(self):
        ledger = json.loads((ROOT / 'registers/execution/r.e.execution-ledger.register.json').read_text(encoding='utf-8'))
        found = {}

        def visit(node):
            if isinstance(node, dict) and node.get('id') in ('EXEC-000075', 'EXEC-000091'):
                check = node.get('formal_closure_check')
                if isinstance(check, dict) and check.get('criteria'):
                    found[node['id']] = next(row for row in check['criteria'] if row['id'] == 'CHK-03')
            if isinstance(node, dict):
                for value in node.values():
                    visit(value)
            elif isinstance(node, list):
                for value in node:
                    visit(value)
        visit(ledger)
        for execution in ('EXEC-000075', 'EXEC-000091'):
            row = found[execution]
            self.assertEqual(row['status'], 'APROVADO')
            self.assertEqual(row['evidence'], [
                'file:audit/chk-evidence/%s-CHK-03.json#sha256:' % execution + row['evidence'][0].split('sha256:')[1]])
            self.assertTrue(row['gate']['closed'])
            self.assertFalse(row['gate']['reviewer_authenticated'])
            manifest = json.loads((ROOT / f'audit/chk-evidence/{execution}-CHK-03.json').read_text(encoding='utf-8'))
            self.assertEqual(manifest['result'], 'PASS')
            self.assertFalse(manifest['formal_closure'])

    def test_chk01_confirmation_closes_only_that_gate(self):
        document = json.loads((ROOT / 'audit/chk-evidence/CHK-01.json').read_text(encoding='utf-8'))
        self.assertEqual(document['result'], 'CONFIRMED')
        self.assertEqual(document['decision_text'], 'Os 97, inclusive o título da atividade')
        self.assertFalse(document['formal_closure'] or document['reviewer_authenticated'])
        self.assertEqual(len(document['rows']), 97)
        self.assertTrue(all(row['decision'] == 'CONFIRMADO' and row['responsible'] == 'mantenedor'
                            and row['included'] for row in document['rows']))
        self.assertEqual(sum(row['delimitation'] == 'SCOPE_RECORDED' for row in document['rows']), 15)
        ledger = json.loads((ROOT / 'registers/execution/r.e.execution-ledger.register.json').read_text(encoding='utf-8'))
        approved = []

        def visit(node):
            if isinstance(node, dict) and isinstance(node.get('formal_closure_check'), dict):
                check = node['formal_closure_check']
                self.assertIsNot(check.get('certified'), True)
                for row in check.get('criteria') or []:
                    if row.get('id') == 'CHK-01' and row.get('status') == 'APROVADO':
                        approved.append(node['id'])
                        self.assertTrue(row['gate']['closed'])
                        self.assertFalse(row['gate']['reviewer_authenticated'])
                        self.assertTrue(row['evidence'][0].startswith('file:audit/chk-evidence/CHK-01.json#sha256:'))
            if isinstance(node, dict):
                for value in node.values():
                    visit(value)
            elif isinstance(node, list):
                for value in node:
                    visit(value)
        visit(ledger)
        self.assertEqual(sorted(set(approved)), ['EXEC-%06d' % number for number in range(1, 98)])

    def test_chk02_runs_for_every_execution_and_does_not_approve_a_gap(self):
        document = json.loads((ROOT / 'audit/chk-evidence/CHK-02.json').read_text(encoding='utf-8'))
        self.assertEqual(document['result'], 'EXECUTED')
        self.assertEqual(document['executed'], 97)
        self.assertEqual(len(document['rows']), 97)
        self.assertFalse(document['formal_closure'] or document['writes_ledger'])
        self.assertEqual(document['passed'], sum(row['result'] == 'PASS' for row in document['rows']))
        self.assertTrue(all(row['result'] == 'GAP' and row['gaps'] for row in document['rows'] if row['subactivities'] == 0))
        self.assertTrue(all(row['result'] == 'PASS' and not row['gaps'] for row in document['rows'] if row['subactivities']))
        ledger = json.loads((ROOT / 'registers/execution/r.e.execution-ledger.register.json').read_text(encoding='utf-8'))

        def visit(node):
            if isinstance(node, dict) and isinstance(node.get('formal_closure_check'), dict):
                for row in node['formal_closure_check'].get('criteria') or []:
                    if row.get('id') == 'CHK-02' and row.get('status') == 'APROVADO':
                        self.assertFalse(any(ref.startswith('file:audit/chk-evidence/CHK-02.json#') for ref in row.get('evidence') or []))
            if isinstance(node, dict):
                for value in node.values():
                    visit(value)
            elif isinstance(node, list):
                for value in node:
                    visit(value)
        visit(ledger)

    def test_every_execution_has_a_subactivity_for_each_criterion(self):
        from tools.efx.chk_evidence import _winners
        ledger = json.loads((ROOT / 'registers/execution/r.e.execution-ledger.register.json').read_text(encoding='utf-8'))
        winners = _winners(ledger)
        self.assertEqual(len(winners), 97)
        preserved = False
        approved = {criterion: set() for criterion in ('CHK-02', 'CHK-04', 'CHK-12')}
        for execution_id, record in winners.items():
            identifiers = {row.get('id') for row in record.get('subactivities') or []}
            preserved = preserved or 'EXEC-000050-A01' in identifiers
            for criterion in ('CHK-01', 'CHK-02', 'CHK-04', 'CHK-13'):
                self.assertIn('%s-%s' % (execution_id, criterion), identifiers)
        self.assertTrue(preserved)

        def visit(node):
            if isinstance(node, dict) and isinstance(node.get('formal_closure_check'), dict):
                check = node['formal_closure_check']
                self.assertIsNot(check.get('certified'), True)
                for row in check.get('criteria') or []:
                    if row.get('id') in approved and row.get('status') == 'APROVADO':
                        approved[row['id']].add(node['id'])
            if isinstance(node, dict):
                for value in node.values():
                    visit(value)
            elif isinstance(node, list):
                for value in node:
                    visit(value)
        visit(ledger)
        self.assertEqual(len(approved['CHK-02']), 97)
        self.assertEqual(approved['CHK-04'], set())
        self.assertEqual(approved['CHK-12'], set())

    def test_pending_items_run_through_the_matrix_without_approval(self):
        document = json.loads((ROOT / 'audit/chk-evidence/pending-matrix.json').read_text(encoding='utf-8'))
        self.assertEqual(document['criteria_executed'], 970)
        self.assertEqual(document['subactivities_executed'], 995)
        self.assertEqual(document['approved'], 0)
        self.assertFalse(document['formal_closure'] or document['writes_ledger'])
        self.assertTrue(all(row['result'] == 'GAP' for row in document['criteria']))
        self.assertTrue(all(row['status'] != 'CONCLUIDO' and row['result'] == 'GAP' for row in document['subactivities']))


if __name__ == '__main__':
    unittest.main()
