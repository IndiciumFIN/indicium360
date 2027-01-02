import copy
import unittest
from pathlib import Path
from unittest.mock import patch

from tools.efx.artifact_ownership import (ACTIVITY, CONTRACT, LEDGER, LINKAGE, MASTER,
                                          read, reconcile, build, evidence_declarations)
from tools.efx.inventory_sync import git_rows, reconcile as reconcile_inventory

ROOT = Path(__file__).resolve().parents[2]


class ArtifactOwnershipTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tree = git_rows(ROOT)
        cls.ledger = read(ROOT, LEDGER)
        cls.contract = evidence_declarations(ROOT, cls.tree, read(ROOT, CONTRACT), cls.ledger)
        cls.master = read(ROOT, MASTER)
        cls.activities = read(ROOT, ACTIVITY)
        cls.linkage = read(ROOT, LINKAGE)
        cls.work = read(ROOT, 'registers/work-status/r.w.artifact-work-status.register.json')
        cls.historical = cls.work['historical_scope']

    def report(self, tree=None, contract=None):
        return reconcile(self.tree if tree is None else tree, self.contract if contract is None else contract,
                         self.ledger, self.master, self.activities, self.historical, self.linkage)

    def test_exact_population_and_no_certificate(self):
        document = self.report()
        counts = document['counts']
        self.assertEqual(document['status'], 'CANDIDATE_MAPPING_COMPLETE')
        self.assertEqual(counts['tracked'], counts['candidate_owned'])
        self.assertEqual(counts['historical'], 507)
        self.assertEqual(counts['deliverables'], sum(len(p.get('documentation', [])) for p in self.master['pilots']))
        self.assertLessEqual(counts['deliverables_without_artifact'], counts['deliverables'])
        self.assertEqual(len({row['path'] for row in document['artifacts']}), counts['tracked'])
        self.assertTrue(all(row['primary_exec'] and row['gate']['criteria'] for row in document['artifacts']))
        self.assertTrue(all(not row['formal_closure'] for row in document['historical_artifacts'] + document['deliverables']))
        self.assertEqual(document['certificate']['status'], 'NOT_ISSUED')

    def test_individual_evidence_has_explicit_ledger_owner(self):
        from tempfile import TemporaryDirectory
        import json
        with TemporaryDirectory() as folder:
            from tools.efx.artifact_ownership import population
            known = population(self.ledger)
            current = {row['path'] for row in self.tree}
            owner = next(eid for eid in sorted(known) if 'audit/executions/' + eid + '.json' not in current)
            other = next(eid for eid in sorted(known) if eid != owner)
            path = 'audit/executions/' + owner + '.json'
            evidence = Path(folder) / path
            evidence.parent.mkdir(parents=True)
            evidence.write_text(json.dumps({'exec': owner,
                'formal_closure_authorized': False, 'publication_authorized': False}))
            tree = self.tree + [{'path': path, 'sha': 'a'*40, 'type': 'blob'}]
            expanded = evidence_declarations(Path(folder), tree, self.contract, self.ledger)
            report = self.report(tree=tree, contract=expanded)
            self.assertEqual(report['status'], 'CANDIDATE_MAPPING_COMPLETE')
            self.assertEqual(next(row for row in report['artifacts'] if row['path'] == path)['primary_exec'],
                             owner)
            evidence.write_text(json.dumps({'exec': other,
                'formal_closure_authorized': False, 'publication_authorized': False}))
            result = self.report(tree=tree, contract=evidence_declarations(Path(folder), tree, self.contract, self.ledger))
            self.assertEqual(result['status'], 'HOLD_MAPPING')

    def test_candidate_transaction_is_idempotent_and_never_writes_source(self):
        from tempfile import TemporaryDirectory
        from tools.efx.inventory_sync import apply
        original = (ROOT / 'MAIN-INVENTORY.json').read_bytes()
        with patch('tools.efx.historical_scope.census', return_value=self.historical), \
             patch('tools.efx.inventory_sync.census', return_value=self.historical), \
             TemporaryDirectory() as folder:
            report = build(ROOT)
            result = apply(ROOT, Path(folder), report)
            self.assertTrue(result['applied'])
            self.assertFalse(result['canonical_writeback'])
            first = {p.name: p.read_bytes() for p in Path(folder).iterdir()}
            self.assertEqual(len(first), 6)
            self.assertTrue(apply(ROOT, Path(folder), report)['applied'])
            self.assertEqual(first, {p.name: p.read_bytes() for p in Path(folder).iterdir()})
        self.assertEqual(original, (ROOT / 'MAIN-INVENTORY.json').read_bytes())

    def test_new_unassigned_path_is_blocked(self):
        result = self.report(tree=self.tree + [{'path': 'new/unmapped.py', 'sha': 'a'*40, 'type': 'blob'}])
        self.assertEqual(result['status'], 'HOLD_MAPPING')
        self.assertEqual(result['new_activity_review'][0]['path'], 'new/unmapped.py')
        self.assertFalse(result['new_activity_review'][0]['creates_execution'])

    def test_duplicate_and_unknown_primary_block(self):
        data = copy.deepcopy(self.contract)
        data['artifacts'].append(data['artifacts'][0])
        self.assertEqual(self.report(contract=data)['new_activity_review'][0]['reason'], 'MULTIPLE_PRIMARY_OWNERS')
        data = copy.deepcopy(self.contract)
        data['artifacts'][0]['owner'] = 'EXEC-999999'
        self.assertEqual(self.report(contract=data)['new_activity_review'][0]['reason'], 'UNKNOWN_EXEC')

    def test_removed_declaration_is_visible(self):
        removed = self.contract['artifacts'][0]['path']
        result = self.report(tree=[row for row in self.tree if row['path'] != removed])
        self.assertEqual(result['status'], 'HOLD_MAPPING')
        self.assertIn(removed, result['stale_declarations'])

    def test_independent_index_matches_tree(self):
        with patch('tools.efx.historical_scope.census', return_value=self.historical):
            report = build(ROOT)
        self.assertTrue(report['audit']['git_index_matches_tree'])

    def test_inventory_snapshot_preserves_retired_and_invalidates_changed(self):
        with patch('tools.efx.inventory_sync.census', return_value=self.historical):
            first = reconcile_inventory(ROOT)
            second = reconcile_inventory(ROOT)
        self.assertEqual(first, second)
        self.assertEqual(first['inventory']['ref'], 'ChuchuBeleza')
        current = {row['path'] for row in first['status']['artifacts']}
        retired = {row['path'] for row in first['status']['retired_operational_artifacts']}
        self.assertEqual(retired, {row['path'] for row in self.work['artifacts']} - current)
        self.assertTrue(all(not row['deletion_authorized'] for row in first['status']['retired_operational_artifacts']))


if __name__ == '__main__':
    unittest.main()
