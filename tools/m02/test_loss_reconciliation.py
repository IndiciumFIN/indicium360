import unittest,tempfile,subprocess
from pathlib import Path
from selective_plan import propose
from loss_reconciliation import reconcile
class Tests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.p=Path(t.name)
        self.git('init','-q');self.git('config','user.name','Test');self.git('config','user.email','test@example.invalid');(self.p/'base').write_text('base');self.a=self.commit();(self.p/'new').write_text('new');self.b=self.commit()
    def git(self,*a):return subprocess.check_output(['git','-C',str(self.p),*a]).decode().strip()
    def commit(self):self.git('add','-A');self.git('commit','-qm','fixture');return self.git('rev-parse','HEAD')
    def runcheck(self,result):return reconcile(self.p,propose(self.p,self.a,self.b),self.a,self.b,result)
    def test_exact(self):self.assertTrue(self.runcheck(self.b)['all_exact'])
    def test_missing(self):self.assertEqual(self.runcheck(self.a)['counts']['MISSING'],1)
    def test_changed(self):
        (self.p/'new').write_text('changed');self.assertEqual(self.runcheck(self.commit())['counts']['DIVERGENT'],1)
    def test_target_loss(self):
        (self.p/'base').unlink();self.assertEqual(self.runcheck(self.commit())['counts']['MISSING'],2)
    def test_extra(self):
        (self.p/'extra').touch();self.assertFalse(self.runcheck(self.commit())['all_exact'])
    def test_tamper(self):
        plan=propose(self.p,self.a,self.b);plan['rows'].pop()
        with self.assertRaises(ValueError):reconcile(self.p,plan,self.a,self.b,self.b)
    def test_external(self):
        (self.p/'link').symlink_to('base');self.b=self.commit();self.assertEqual(self.runcheck(self.b)['counts']['HOLD_EXTERNAL_OR_LINK'],1)
    def test_no_delete(self):self.assertFalse(self.runcheck(self.b)['deletion_authorized'])
    def test_determinism(self):self.assertEqual(self.runcheck(self.b),self.runcheck(self.b))
