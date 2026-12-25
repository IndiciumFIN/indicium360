import subprocess
import tempfile
import unittest
from pathlib import Path
from ci_impact import plan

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
