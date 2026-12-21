import sys
import tempfile
import subprocess
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools/normalizacao"))
from current_position import position

class NamespaceTests(unittest.TestCase):
    def test_scoped_inventory(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            def git(*args):
                subprocess.check_call(["git","-C",d,*args],stdout=subprocess.DEVNULL)
            git("init")
            git("config","user.email","test@example.invalid")
            git("config","user.name","Test")
            (root/"efx").mkdir()
            (root/"efx"/"a.txt").write_text("a")
            (root/"outside.txt").write_text("b")
            git("add",".")
            git("commit","-m","fixture")
            self.assertEqual([e["path"] for e in position(root/"efx","HEAD")["entries"]],["a.txt"])
            self.assertEqual(position(root,"HEAD")["artifact_count"],2)
