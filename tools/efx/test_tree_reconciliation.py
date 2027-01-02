import unittest

from tools.efx.tree_reconciliation import evaluate


def row(path, kind, sha, mode='100644', size=None):
    result = {'path': path, 'type': kind, 'mode': mode, 'sha': sha}
    if size is not None:
        result['size'] = size
    return result


class FullTreeReconciliation(unittest.TestCase):
    def setUp(self):
        self.source = [
            row('.hidden-root-file', 'blob', 'a' * 40, size=4),
            row('MAIN-INVENTORY.json', 'blob', 'b' * 40, size=8),
            row('nested', 'tree', 'c' * 40, mode='040000'),
            row('nested/tool.py', 'blob', 'd' * 40, size=9),
            row('vendor/module', 'commit', 'e' * 40, mode='160000'),
        ]
        self.inventory = {'entries': self.source}
        self.status = {'artifacts': [
            {'path': r['path'], 'blob_sha': r['sha']} for r in self.source if r['type'] == 'blob'
        ]}
        self.pilots = {}
        self.ownership = {'files': [
            {'path': r['path'], 'owner': 'OWNER-X'}
            for r in self.source if r['type'] == 'blob'
        ]}

    def test_full_tree_includes_root_and_directories(self):
        result = evaluate(self.source, self.source, self.inventory, self.status,
                          self.pilots, self.ownership, [])
        self.assertTrue(result['ok'])
        self.assertEqual(result['counts']['recorded_tree']['total'], 5)
        self.assertEqual(result['ownership_status'], 'PASS')

    def test_missing_owner_blocks_global_pass(self):
        ownership = {'files': self.ownership['files'][:-1]}
        result = evaluate(self.source, self.source, self.inventory, self.status,
                          self.pilots, ownership, [])
        self.assertFalse(result['ok'])
        self.assertFalse(result['checks']['every_blob_has_declared_owner'])
        self.assertEqual(result['ownership_status'], 'HOLD_OWNER_ASSIGNMENT')
        self.assertEqual(result['gaps']['files_without_declared_owner'], ['nested/tool.py'])

    def test_candidate_owner_does_not_replace_declared_owner(self):
        ownership = {'files': [
            row for row in self.ownership['files']
            if row['path'] != 'nested/tool.py'
        ] + [{'path': 'nested/tool.py', 'candidate_owner': 'CANDIDATE-X'}]}
        result = evaluate(self.source, self.source, self.inventory, self.status,
                          self.pilots, ownership, [])
        self.assertFalse(result['ok'])
        self.assertEqual(result['gaps']['files_without_declared_owner'], ['nested/tool.py'])

    def test_unregistered_file_outside_prior_artifact_set_fails(self):
        extra = row('root-extra.dat', 'blob', 'f' * 40, size=3)
        result = evaluate(self.source, self.source + [extra], self.inventory, self.status,
                          self.pilots, self.ownership, ['root-extra.dat'])
        self.assertFalse(result['ok'])
        self.assertIn('root-extra.dat', result['gaps']['head_path_mismatches'])
        self.assertIn('root-extra.dat', result['gaps']['changes_outside_mutual_registers'])

    def test_one_register_write_behind_is_explicitly_allowed(self):
        changed = list(self.source)
        changed[1] = row('MAIN-INVENTORY.json', 'blob', 'f' * 40, size=8)
        result = evaluate(self.source, changed, self.inventory, self.status,
                          self.pilots, self.ownership, ['MAIN-INVENTORY.json'])
        self.assertTrue(result['ok'])

    def test_inventory_snapshot_cannot_omit_root_file(self):
        inventory = {'entries': self.source[1:]}
        result = evaluate(self.source, self.source, inventory, self.status,
                          self.pilots, self.ownership, [])
        self.assertFalse(result['checks']['inventory_matches_recorded_tree'])

    def test_work_status_must_cover_every_blob_and_hash(self):
        status = {'artifacts': self.status['artifacts'][:-1]}
        result = evaluate(self.source, self.source, self.inventory, status,
                          self.pilots, self.ownership, [])
        self.assertFalse(result['checks']['work_status_covers_every_blob'])

    def test_non_mutual_blob_changes_are_not_accepted(self):
        changed = list(self.source)
        changed[0] = row('.hidden-root-file', 'blob', 'f' * 40, size=4)
        result = evaluate(self.source, changed, self.inventory, self.status,
                          self.pilots, self.ownership, ['.hidden-root-file'])
        self.assertFalse(result['checks']['only_mutual_registers_changed_since_snapshot'])


if __name__ == '__main__':
    unittest.main()
