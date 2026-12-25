import unittest, tempfile, subprocess
from pathlib import Path
from artifact_audit import audit
class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup);self.p=Path(self.tmp.name)
        self.git('init','-q');self.git('config','user.email','test@example.org');self.git('config','user.name','Test')
    def git(self,*a): return subprocess.check_output(['git','-C',str(self.p),*a]).decode().strip()
    def run_files(self,files,**kw):
        for n,v in files.items(): (self.p/n).write_bytes(v)
        self.git('add','.');self.git('commit','-qm','fixture');return audit(self.p,self.git('rev-parse','HEAD'),**kw)
    def test_valid(self):
        r=self.run_files({'a.py':b'x=1','a.json':b'{}'});self.assertEqual(r['finding_count'],0);self.assertFalse(r['functional_approval'])
    def test_invalid_python(self): self.assertEqual(self.run_files({'a.py':b'def !'})['finding_count'],1)
    def test_duplicate_json(self): self.assertEqual(self.run_files({'a.json':b'{"a":1,"a":2}'})['finding_count'],1)
    def test_nonfinite(self): self.assertEqual(self.run_files({'a.json':b'NaN'})['finding_count'],1)
    def test_unsupported(self): self.assertIn('HOLD_UNSUPPORTED_FORMAT',self.run_files({'a.bin':b'x'})['rows'][0]['findings'])
    def test_yaml(self): self.assertIn('HOLD_FORMAT_VALIDATOR',self.run_files({'a.yml':b'x: y'})['rows'][0]['findings'])
    def test_limit(self): self.assertIn('HOLD_SIZE_LIMIT',self.run_files({'a.py':b'x=1'},max_bytes=1)['rows'][0]['findings'])
    def test_lfs(self): self.assertIn('HOLD_LFS_CONTENT',self.run_files({'a.bin':b'version https://git-lfs.github.com/spec/v1\n'})['rows'][0]['findings'])
    def test_collision(self): self.assertEqual(self.run_files({'a.py':b'x=1','A.py':b'x=2'})['finding_count'],2)
    def test_no_execution(self):
        r=self.run_files({'a.py':b'raise RuntimeError("do not run")'});self.assertEqual(r['finding_count'],0);self.assertFalse(r['deletion_authorized'])

    def test_total_budget(self):
        r=self.run_files({'a.py':b'x=1','b.py':b'x=2'},max_total_bytes=3)
        self.assertEqual(r['bytes_processed'],3)
        self.assertIn('HOLD_TOTAL_BUDGET',r['rows'][1]['findings'])
    def test_invalid_budget(self):
        with self.assertRaises(ValueError): audit(self.p,'HEAD',max_total_bytes=0)
