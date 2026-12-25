import subprocess
import tempfile
import unittest
from pathlib import Path
from ci_impact import plan, resolve_dependency_impact

class ImpactTests(unittest.TestCase):
    def test_shadow_planner(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            def git(*args):
                return subprocess.check_output(['git','-C',tmp,*args]).decode().strip()
            git('init','-q')
            git('config','user.email','test@example.invalid')
            git('config','user.name','Test')
            (root/'README.md').write_text('base')
            git('add','.')
            git('commit','-qm','base')
            base=git('rev-parse','HEAD')
            (root/'README.md').write_text('changed')
            git('commit','-qam','docs')
            head=git('rev-parse','HEAD')
            result=plan(base,head,root)
            self.assertEqual(result['mode'],'TARGETED_CANDIDATE')
            self.assertEqual(result['required_execution'],'FULL')
            self.assertEqual(result['changed_paths'],['README.md'])
            self.assertEqual(plan(head,head,root)['mode'],'FULL')
            self.assertEqual(plan('missing',head,root)['mode'],'FULL')
            (root/'validators').mkdir()
            (root/'validators'/'example.py').write_text('pass')
            git('add','.')
            git('commit','-qm','critical')
            self.assertEqual(plan(head,git('rev-parse','HEAD'),root)['mode'],'FULL')

    def test_transitive_impact(self):
        graph={'contract':[], 'kernel':['contract'], 'workflow':['kernel'], 'unrelated':[]}
        old={name:'a'*64 for name in graph}
        new=dict(old, contract='b'*64)
        result=resolve_dependency_impact(graph,old,graph,new)
        self.assertEqual(result['direct']['modified'],['contract'])
        self.assertEqual(result['impacted'],['contract','kernel','workflow'])
        self.assertFalse(result['reuse_authorized'])
        self.assertEqual(result['required_execution'],'FULL')

    def test_dependency_failure_is_closed(self):
        old={'a':'a'*64,'b':'b'*64}
        graph={'a':[],'b':['a']}
        for invalid in ({'a':['b'],'b':['a']},{'a':[],'b':['missing']},{'a':[]}):
            with self.subTest(graph=invalid):
                result=resolve_dependency_impact(graph,old,invalid,old)
                self.assertEqual(result['status'],'HOLD_INVALID_DEPENDENCIES')
                self.assertEqual(result['required_execution'],'FULL')
                self.assertFalse(result['reuse_authorized'])
