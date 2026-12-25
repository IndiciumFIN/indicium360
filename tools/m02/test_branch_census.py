import unittest, tempfile, subprocess
from pathlib import Path
from branch_census import parse, census, changes
A='a'*40; B='b'*40
class Tests(unittest.TestCase):
    def test_parse(self): self.assertEqual(parse(f'{A}\trefs/heads/main'),{'refs/heads/main':A})
    def test_empty(self):
        with self.assertRaises(ValueError): parse('')
    def test_duplicate(self):
        with self.assertRaises(ValueError): parse(f'{A}\trefs/heads/main\n{B}\trefs/heads/main')
    def test_bad_hash(self):
        with self.assertRaises(ValueError): parse('bad\trefs/heads/main')
    def test_missing_main(self):
        with self.assertRaises(ValueError): parse(f'{A}\trefs/heads/other')
    def test_changes(self): self.assertEqual(changes({'a':A,'b':A},{'a':B,'c':A}),{'added':['c'],'removed':['b'],'modified':['a']})
    def test_real_git(self):
        with tempfile.TemporaryDirectory() as d:
            def git(*args): return subprocess.check_output(['git','-C',d,*args],stderr=subprocess.DEVNULL,text=True).strip()
            git('init','-b','main'); git('-c','user.name=Test','-c','user.email=test@example.invalid','commit','--allow-empty','-m','baseline'); git('branch','pilot')
            result=census(d); self.assertEqual(result['count'],2); self.assertFalse(result['deletion_authorized']); self.assertEqual(result['branches']['refs/heads/main'],git('rev-parse','HEAD'))
