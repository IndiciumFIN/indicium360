import unittest,tempfile,subprocess
from pathlib import Path
from commit_divergence import compare
class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.p=Path(self.tmp.name)
        self.g('init','-q','-b','main');self.g('config','user.name','Test');self.g('config','user.email','test@example.invalid');self.base=self.commit('a','a')
    def g(self,*a):return subprocess.check_output(['git','-C',str(self.p),*a],stderr=subprocess.PIPE).decode().strip()
    def commit(self,n,v):
        (self.p/n).write_text(v);self.g('add','--',n);self.g('commit','-qm',n);return self.g('rev-parse','HEAD')
    def test_identical(self):self.assertEqual(compare(self.p,self.base,self.base)['relation'],'IDENTICAL')
    def test_ahead(self):
        s=self.commit('b','b');r=compare(self.p,self.base,s);self.assertEqual((r['relation'],r['source_only'],r['behind']),('AHEAD',[s],0))
    def test_behind(self):self.assertEqual(compare(self.p,self.commit('b','b'),self.base)['relation'],'BEHIND')
    def test_diverged(self):
        t=self.commit('t','t');self.g('checkout','-qb','other',self.base);s=self.commit('s','s');r=compare(self.p,t,s);self.assertEqual((r['relation'],r['merge_bases'],r['target_only'],r['source_only']),('DIVERGED',[self.base],[t],[s]))
    def test_delta(self):
        s=self.commit('a','changed');self.assertEqual(compare(self.p,self.base,s)['tree_delta'][0]['status'],'M')
    def test_pinned(self):
        s=self.commit('b','b');r=compare(self.p,self.base,s);self.commit('c','c');self.assertEqual(r,compare(self.p,self.base,s))
    def test_invalid(self):
        with self.assertRaises(ValueError):compare(self.p,'HEAD',self.base)
    def test_no_authorization(self):self.assertFalse(compare(self.p,self.base,self.base)['deletion_authorized'])
    def test_shallow(self):
        self.commit('b','b');dest=self.p/'shallow';self.g('clone','-q','--depth=1','file://'+str(self.p),str(dest));oid=subprocess.check_output(['git','-C',str(dest),'rev-parse','HEAD']).decode().strip()
        with self.assertRaisesRegex(ValueError,'SHALLOW'):compare(dest,oid,oid)
if __name__=='__main__':unittest.main()
