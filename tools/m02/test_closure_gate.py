import unittest,tempfile
from pathlib import Path
from branch_backup import backup,run
from selective_plan import propose
from closure_gate import evaluate
class GateTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.p=Path(t.name);self.r=self.p/'repo';self.b=self.p/'backup.bundle'
        run('init','-b','main',self.r);self.git('config','user.name','Test');self.git('config','user.email','test@example.invalid');(self.r/'a').write_text('a');self.git('add','a');self.git('commit','-m','base');self.base=self.git('rev-parse','HEAD').decode().strip();self.git('checkout','-b','other');(self.r/'b').write_text('b');self.git('add','b');self.git('commit','-m','new');self.source=self.git('rev-parse','HEAD').decode().strip();self.git('checkout','main');self.git('merge','--ff-only','other');self.plan=propose(self.r,self.base,self.source);self.report=backup(str(self.r),self.b)
    def git(self,*a):return run('-C',self.r,*a)
    def check(self):return evaluate(self.r,str(self.r),'refs/heads/other','refs/heads/main',self.base,self.plan,self.b,self.report)
    def test_local_pass_hold(self):
        r=self.check();self.assertTrue(r['local_checks_pass']);self.assertFalse(r['eligible']);self.assertFalse(r['deletion_authorized'])
    def test_missing_recovery(self):
        self.git('reset','--hard',self.base);r=self.check();self.assertIn('RECOVERY_INCOMPLETE',r['holds']);self.assertIn('SOURCE_HISTORY_NOT_IN_TARGET',r['holds']);self.assertIn('BACKUP_REFS_STALE',r['holds'])
    def test_tamper(self):
        self.plan['rows'].pop()
        with self.assertRaises(ValueError):self.check()
    def test_corrupt(self):
        self.b.write_bytes(b'bad')
        with self.assertRaises(ValueError):self.check()
    def test_main_protected(self):
        with self.assertRaises(ValueError):evaluate(self.r,str(self.r),'refs/heads/main','refs/heads/other',self.base,self.plan,self.b,self.report)
    def test_no_mutation(self):
        before=self.git('show-ref');self.check();self.assertEqual(before,self.git('show-ref'))
