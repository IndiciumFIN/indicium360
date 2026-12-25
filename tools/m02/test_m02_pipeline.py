import unittest,tempfile,base64
from pathlib import Path
from branch_backup import run
from m02_pipeline import diagnose,collisions
class PipelineTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.p=Path(t.name);self.r=self.p/'repo';run('init','-b','main',self.r);self.git('config','user.name','Test');self.git('config','user.email','test@example.invalid');(self.r/'a.json').write_text('{}');self.git('add','.');self.git('commit','-m','base');self.base=self.git('rev-parse','HEAD').decode().strip();self.git('checkout','-b','other');(self.r/'b.py').write_text('x=1');self.git('add','.');self.git('commit','-m','new');self.git('checkout','main')
    def git(self,*a):return run('-C',self.r,*a)
    def check(self,**kw):return diagnose(self.r,str(self.r),'refs/heads/main','refs/heads/other',[],**kw)
    def test_missing(self):
        r=self.check();self.assertFalse(r['G08']['all_exact']);self.assertEqual(r['G09']['status'],'HOLD_NO_BACKUP')
    def test_full_pipeline(self):
        self.git('merge','--ff-only','other');r=self.check(original_target=self.base,bundle=self.p/'backup.bundle');self.assertTrue(r['G08']['all_exact']);self.assertTrue(r['G10']['local_checks_pass']);self.assertFalse(r['deletion_authorized']);self.assertEqual(r['formal_gates_approved'],0)
    def test_determinism(self):self.assertEqual(self.check(),self.check())
    def test_no_mutation(self):
        before=self.git('show-ref');self.check();self.assertEqual(before,self.git('show-ref'))
    def test_collision(self):
        enc=lambda p:base64.b64encode(p).decode();self.assertEqual(collisions({'rows':[{'path_b64':enc(b'a')},{'path_b64':enc(b'a/b')}]}),sorted([enc(b'a'),enc(b'a/b')]))
    def test_protected(self):
        with self.assertRaises(ValueError):diagnose(self.r,str(self.r),'refs/heads/other','refs/heads/main',[])
