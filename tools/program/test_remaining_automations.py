import hashlib
import tempfile
import unittest
from pathlib import Path
from remaining_automations import (coverage_drop, deterministic_reference_repair, exec_stagnation,
    global_platform_certification, new_activity_policy, obsolete_artifact, orphan_files,
    rollback_plan, semantic_activity_dedup, weighted_progress)


class Tests(unittest.TestCase):
    def test_orphans_ignore_imported_and_entrypoints(self):
        result = orphan_files(['a.py', 'b.py', 'c.py'], {'a.py'}, {'c.py'})
        self.assertEqual(result['paths'], ['b.py'])
        self.assertFalse(result['certified'])

    def test_obsolete_does_not_invent_a_clean_tree(self):
        result = obsolete_artifact({'a': 'old'}, {})
        self.assertEqual(result['status'], 'CURRENT_TREE_ABSENT')
        result = obsolete_artifact({'a': 'old'}, {'a': 'new'})
        self.assertEqual(result['paths'], ['a'])

    def test_exact_activity_duplicates_and_no_created_exec(self):
        result = semantic_activity_dedup([
            {'id': 'EXEC-000001', 'activity': 'Fechar  o  gate'},
            {'id': 'EXEC-000002', 'activity': 'fechar o gate'}])
        self.assertEqual(result['duplicates'][0]['ids'], ['EXEC-000001', 'EXEC-000002'])
        created = new_activity_policy(['fechar o gate'], 'Fechar o gate')
        self.assertEqual(created['decision'], 'DUPLICATE_NOT_CREATED')
        self.assertFalse(created['created'])

    def test_weights_are_not_invented(self):
        self.assertIsNone(weighted_progress([{'status': 'MERGED'}])['progress'])
        self.assertIsNone(weighted_progress([{'weight': True, 'status': 'MERGED'}])['progress'])
        self.assertEqual(weighted_progress([
            {'weight': 1, 'status': 'MERGED'}, {'weight': 3, 'status': 'PLANEJADO'}])['progress'], 0.25)

    def test_repair_is_not_applied_and_certification_stays_blocked(self):
        repair = deterministic_reference_repair(['b.py', 'a.py'], ['pkg/a.py', 'other/a.py', 'pkg/b.py'])
        self.assertEqual(repair['proposals'][0]['replacement'], 'pkg/b.py')
        self.assertIsNone(repair['proposals'][1]['replacement'])
        self.assertFalse(repair['apply_authorized'])
        self.assertEqual(coverage_drop(10, 9)['status'], 'DROP')
        self.assertEqual(coverage_drop(None, 9)['status'], 'INSUFFICIENT_HISTORY')
        self.assertEqual(exec_stagnation([{'id': 'EXEC-000001', 'status': 'PLANEJADO'}])['status'], 'INSUFFICIENT_HISTORY')
        blocked = global_platform_certification()
        self.assertEqual(blocked['status'], 'BLOCKED')
        self.assertFalse(blocked['certified'])
        self.assertFalse(blocked['formal_closure'])

    def test_rollback_checks_bundle_bytes(self):
        self.assertEqual(rollback_plan({'sha256': 'b' * 64, 'branches': {'refs/heads/x': 'a' * 40}})['status'], 'HASH_FORMAT_ONLY')
        with tempfile.TemporaryDirectory() as tmp:
            bundle = Path(tmp) / 'backup.bundle'
            bundle.write_bytes(b'bundle')
            digest = hashlib.sha256(b'bundle').hexdigest()
            matched = rollback_plan({'sha256': digest, 'branches': {'refs/heads/x': 'a' * 40}, 'path': str(bundle)})
            self.assertEqual(matched['status'], 'RESTORABLE_NOT_EXECUTED')
            self.assertTrue(matched['bytes_verified'])
            self.assertFalse(matched['executed'])
            mismatched = rollback_plan({'sha256': 'b' * 64, 'branches': {'refs/heads/x': 'a' * 40}, 'path': str(bundle)})
            self.assertEqual(mismatched['status'], 'BACKUP_HASH_MISMATCH')
