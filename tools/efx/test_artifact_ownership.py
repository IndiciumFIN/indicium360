import copy
import unittest
from pathlib import Path
from unittest.mock import patch

from tools.efx.artifact_ownership import (ACTIVITY, CONTRACT, LEDGER, LINKAGE, MASTER,
                                          read, reconcile, build)
from tools.efx.inventory_sync import git_rows, reconcile as reconcile_inventory

ROOT = Path(__file__).resolve().parents[2]


class ArtifactOwnershipTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tree = git_rows(ROOT)
        cls.contract = read(ROOT, CONTRACT)
        cls.ledger = read(ROOT, LEDGER)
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
        self.assertEqual(counts['deliverables'], 5480)
        self.assertEqual(counts['deliverables_without_artifact'], 5480)
        self.assertEqual(len({row['path'] for row in document['artifacts']}), counts['tracked'])
        self.assertTrue(all(row['primary_exec'] and row['gate']['criteria'] for row in document['artifacts']))
        self.assertTrue(all(not row['formal_closure'] for row in document['historical_artifacts'] + document['deliverables']))
        self.assertEqual(document['certificate']['status'], 'NOT_ISSUED')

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
