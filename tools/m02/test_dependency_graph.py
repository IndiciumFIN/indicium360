import unittest,tempfile,subprocess,base64
from pathlib import Path
from dependency_graph import analyze

def key(s): return base64.b64encode(s.encode()).decode()
def edge(a,b): return {'source':key(a),'target':key(b)}
class GraphTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.repo=Path(self.tmp.name)
        def git(*a): return subprocess.check_output(['git','-C',str(self.repo),*a],stderr=subprocess.DEVNULL)
        git('init');git('config','user.email','test@example.invalid');git('config','user.name','Test')
        for n in 'abc': (self.repo/n).write_text(n)
        git('add','.');git('commit','-m','fixture');self.commit=git('rev-parse','HEAD').decode().strip()
    def run_graph(self,edges=(),changed=()): return analyze(self.repo,self.commit,edges,changed)
    def test_transitive(self): self.assertEqual(self.run_graph([edge('a','b'),edge('b','c')],[key('c')])['impacted'],sorted(map(key,'abc')))
    def test_missing(self): self.assertEqual(len(self.run_graph([edge('a','z')])['missing']),1)
    def test_cycle(self): self.assertEqual(len(self.run_graph([edge('a','b'),edge('b','a')])['cycle_or_blocked']),2)
    def test_self_cycle(self): self.assertEqual(self.run_graph([edge('a','a')])['cycle_or_blocked'],[key('a')])
    def test_duplicate(self):
        with self.assertRaises(ValueError): self.run_graph([edge('a','b')]*2)
    def test_unknown_change(self):
        with self.assertRaises(ValueError): self.run_graph(changed=[key('z')])
    def test_no_approval(self): self.assertFalse(self.run_graph()['deletion_authorized'])
    def test_deterministic(self):
        e=[edge('a','b'),edge('b','c')];self.assertEqual(self.run_graph(e),self.run_graph(e[::-1]))
    def test_coverage(self): self.assertEqual(len(self.run_graph()['undeclared_sources']),3)
