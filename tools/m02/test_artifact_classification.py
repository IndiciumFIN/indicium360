import unittest, tempfile, subprocess, pathlib, os, base64
from artifact_classification import classify
class Tests(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory();self.addCleanup(self.t.cleanup);self.p=pathlib.Path(self.t.name)
        self.git('init','-q');self.git('config','user.email','test@example.org');self.git('config','user.name','Test')
        for n in ('same','move','change','mode','gone'): (self.p/n).write_text(n)
        self.git('add','.');self.git('commit','-qm','base');self.a=self.git('rev-parse','HEAD')
        (self.p/'move').rename(self.p/'renamed');(self.p/'change').write_text('new');(self.p/'gone').unlink();(self.p/'fresh').write_text('fresh');os.chmod(self.p/'mode',0o755)
        (self.p/'lfs').write_text('version https://git-lfs.github.com/spec/v1\noid sha256:'+'a'*64+'\nsize 42\n')
        self.git('add','.');self.git('commit','-qm','next');self.b=self.git('rev-parse','HEAD')
        self.r=classify(self.p,self.a,self.b);self.rows={base64.b64decode(x['path_b64']).decode():x for x in self.r['rows']}
    def git(self,*args): return subprocess.check_output(['git','-C',str(self.p),*args]).decode().strip()
    def test_same(self): self.assertEqual(self.rows['same']['classification'],'IDENTICAL')
    def test_rename(self): self.assertEqual(self.rows['renamed']['classification'],'EXACT_CONTENT_CANDIDATE');self.assertEqual(self.rows['renamed']['matching_target_paths'],['bW92ZQ=='])
    def test_divergent(self): self.assertEqual(self.rows['change']['classification'],'DIVERGENT')
    def test_mode(self): self.assertEqual(self.rows['mode']['classification'],'MODE_CHANGED')
    def test_exclusive(self): self.assertEqual(self.rows['fresh']['classification'],'SOURCE_ONLY');self.assertEqual(self.rows['gone']['classification'],'TARGET_ONLY')
    def test_lfs(self): self.assertTrue(self.rows['lfs']['source']['lfs_pointer'])
    def test_hash(self): self.assertEqual(len(self.rows['same']['source']['content_sha256']),64)
    def test_determinism(self): self.assertEqual(self.r,classify(self.p,self.a,self.b))
    def test_no_delete(self): self.assertFalse(self.r['deletion_authorized']);self.assertTrue(all(not x['deletion_authorized'] for x in self.r['rows']))
    def test_coverage(self): self.assertEqual(self.r['target_count'],5);self.assertEqual(self.r['source_count'],6)
