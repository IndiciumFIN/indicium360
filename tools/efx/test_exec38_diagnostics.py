import unittest,tempfile,pathlib
from tools.efx.exec38_diagnostics import *
class Tests(unittest.TestCase):
 def test_census(self):
  self.assertEqual(census({'entries':[{'completion_plan':{'remaining':2,'items':[{'id':'a','status':'PARCIAL'},{'id':'b','status':'MERGED'}]}}]})['delta'],1)
 def test_graph_cycle(self): self.assertTrue(graph([{'id':'a','dependencies':['a']}])['cycles'])
 def test_graph_missing(self): self.assertEqual(graph([{'id':'a','dependencies':['b']}])['unresolved'],[['a','b']])
 def test_compare(self): self.assertEqual(compare({'a':1},{'a':2})['changed'],['a'])
 def test_duplicates(self): self.assertEqual(duplicates({'a':{'sha':'x'},'b':{'sha':'x'}}),{'x':['a','b']})
 def test_criteria(self): self.assertEqual(len(criteria({})['missing']),13)
 def test_fingerprint(self): self.assertEqual(fingerprint({'a':1,'b':2}),fingerprint({'b':2,'a':1}))
 def test_scope(self): self.assertEqual(len(IDS),38)
if __name__=='__main__': unittest.main()
