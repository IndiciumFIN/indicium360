import unittest
from test_dependency_graph import GraphTests, edge, key

class Corrections(unittest.TestCase):
    def setUp(self):
        from test_dependency_graph import GraphTests
        self.fixture=GraphTests(); self.fixture.setUp(); self.addCleanup(self.fixture.doCleanups)
    def run_graph(self,*args): return self.fixture.run_graph(*args)
    def test_blocked_not_cyclic(self):
        r=self.run_graph([edge('a','b'),edge('b','a'),edge('c','a')]); self.assertEqual(r['cyclic_nodes'],sorted(map(key,'ab'))); self.assertEqual(r['blocked_by_cycle'],[key('c')])
    def test_separate_components(self):
        r=self.run_graph([edge('a','a'),edge('b','c'),edge('c','b'),edge('a','b')]); self.assertEqual(r['cycle_components'],sorted([[key('a')],sorted(map(key,'bc'))]))
    def test_direct_transitive(self):
        r=self.run_graph([edge('a','b'),edge('b','c')],[key('c')]); self.assertEqual(r['direct_impact'],[key('b')]); self.assertEqual(r['transitive_only_impact'],[key('a')])
    def test_no_cycle(self):
        r=self.run_graph([edge('a','b')]); self.assertEqual(r['cycle_components'],[]); self.assertEqual(r['blocked_by_cycle'],[])
    def test_changed_cycle(self):
        r=self.run_graph([edge('a','b'),edge('b','a')],[key('a')]); self.assertEqual(r['direct_impact'],[key('b')]); self.assertEqual(r['transitive_only_impact'],[])
# Avoid duplicate discovery of imported fixture.
del GraphTests
