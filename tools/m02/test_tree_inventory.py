import tempfile, subprocess, unittest, os
from pathlib import Path
from tree_inventory import inventory,verify
class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup); self.p=Path(self.tmp.name)
        self.git('init','-q');self.git('config','user.email','test@example.invalid');self.git('config','user.name','Test')
        (self.p/'dir').mkdir();(self.p/'dir'/'a').write_bytes(b'abc');(self.p/'run').write_text('x');(self.p/'run').chmod(0o755);(self.p/'link').symlink_to('dir/a');self.git('add','.');self.git('commit','-qm','base');self.sha=self.git('rev-parse','HEAD').decode().strip()
    def git(self,*a):return subprocess.check_output(['git','-C',str(self.p),*a])
    def test_counts(self):
        d=inventory(self.p,self.sha);self.assertEqual((d['entry_count'],d['blob_count']),(4,3))
    def test_modes(self):
        d={r['path']:r for r in inventory(self.p,self.sha)['entries']};self.assertEqual(d['run']['mode'],'100755');self.assertEqual(d['link']['mode'],'120000');self.assertEqual(d['dir/a']['size'],3)
    def test_verify(self):self.assertTrue(verify(self.p,inventory(self.p,self.sha)))
    def test_tamper(self):
        d=inventory(self.p,self.sha);d['entries'].pop();self.assertFalse(verify(self.p,d))
    def test_pinned(self):
        d=inventory(self.p,self.sha);(self.p/'new').touch();self.git('add','.');self.git('commit','-qm','new');self.assertTrue(verify(self.p,d))
    def test_ref_rejected(self):
        with self.assertRaises(ValueError):inventory(self.p,'HEAD')
    def test_tree_rejected(self):
        with self.assertRaises(ValueError):inventory(self.p,self.git('rev-parse','HEAD^{tree}').decode().strip())
    def test_special_path(self):
        (self.p/'a\tb\nc').touch();self.git('add','.');self.git('commit','-qm','special');d=inventory(self.p,self.git('rev-parse','HEAD').decode().strip());self.assertIn('a\tb\nc',[r['path'] for r in d['entries']])
    def test_gitlink(self):
        self.git('update-index','--add','--cacheinfo','160000,'+self.sha+',sub');self.git('commit','-qm','gitlink');d=inventory(self.p,self.git('rev-parse','HEAD').decode().strip());self.assertEqual(next(r for r in d['entries'] if r['path']=='sub')['type'],'commit')

    def test_replacement_rejected(self):
        (self.p/'new').touch();self.git('add','.');self.git('commit','-qm','new')
        self.git('replace',self.sha,'HEAD')
        with self.assertRaisesRegex(ValueError,'REPLACEMENT_REFS'): inventory(self.p,self.sha)
