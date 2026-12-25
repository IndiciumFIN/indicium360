import unittest
import test_branch_backup
import test_closure_gate
from branch_backup import backup,restore,run
class TagsTests(unittest.TestCase):
    setUp=test_branch_backup.BackupTests.setUp
    def test_annotated_and_lightweight(self):
        run('-C',self.repo,'tag','light','main')
        run('-C',self.repo,'tag','-a','annotated','-m','tag','other')
        r=backup(str(self.repo),self.bundle)
        self.assertEqual(len(r['tags']),2)
        self.assertEqual(restore(self.bundle,r['branches'],r['sha256'],r['tags']),r['trees'])
        with self.assertRaisesRegex(ValueError,'TAGS'): restore(self.bundle,r['branches'],r['sha256'],{})
class TagGateTests(unittest.TestCase):
    setUp=test_closure_gate.GateTests.setUp
    git=test_closure_gate.GateTests.git
    check=test_closure_gate.GateTests.check
    def test_stale_tags(self):
        self.git('tag','new');r=self.check();self.assertIn('BACKUP_TAGS_STALE_OR_UNVERIFIED',r['holds']);self.assertFalse(r['local_checks_pass'])
    def test_legacy_report(self):
        self.report.pop('tags');self.assertFalse(self.check()['local_checks_pass'])
