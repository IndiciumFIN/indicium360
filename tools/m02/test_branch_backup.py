import tempfile, unittest
from pathlib import Path
from branch_backup import backup, restore, run, sha
class BackupTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name); self.repo=self.root/'source'; self.bundle=self.root/'backup.bundle'
        run('init','-b','main',self.repo)
        run('-C',self.repo,'config','user.email','test@example.invalid');run('-C',self.repo,'config','user.name','Test')
        (self.repo/'a').write_text('original');run('-C',self.repo,'add','a');run('-C',self.repo,'commit','-m','base')
        run('-C',self.repo,'checkout','-b','other');(self.repo/'a').write_text('different');run('-C',self.repo,'commit','-am','other')
    def test_restore(self):
        r=backup(str(self.repo),self.bundle);self.assertEqual(len(r['branches']),2);self.assertEqual(restore(self.bundle,r['branches'],r['sha256']),r['trees']);self.assertFalse(r['deletion_authorized'])
    def test_corrupt(self):
        r=backup(str(self.repo),self.bundle);self.bundle.write_bytes(b'bad')
        with self.assertRaisesRegex(ValueError,'HASH'): restore(self.bundle,r['branches'],r['sha256'])
    def test_wrong_refs(self):
        r=backup(str(self.repo),self.bundle)
        with self.assertRaisesRegex(ValueError,'REFS'): restore(self.bundle,{},r['sha256'])
    def test_no_overwrite(self):
        self.bundle.write_bytes(b'keep')
        with self.assertRaises(FileExistsError): backup(str(self.repo),self.bundle)
        self.assertEqual(self.bundle.read_bytes(),b'keep')
    def test_source_unchanged(self):
        before=run('-C',self.repo,'show-ref');backup(str(self.repo),self.bundle);self.assertEqual(before,run('-C',self.repo,'show-ref'))
if __name__=='__main__': unittest.main()
