"""Rebuild previously verified files using an isolated git tree."""
import hashlib,subprocess,tempfile,shutil
from pathlib import Path
import sys

sha='8efe653237b02591858c10a77dbbd7f4f390960d'
expected={'index.html':'c2ea23cd29d2b051d46c2b1e489efb3978916cc60c9b4fa5dece620a551d704c',
          'bench.html':'f56f0cf497ade60092e3449c2f555a8679513fbfae0f6662ae3fff48055767f9'}
with tempfile.TemporaryDirectory() as temp:
    snapshot=Path(temp)/'prior'
    snapshot.mkdir()
    tar=Path(temp)/'snapshot.tar'
    git_root=subprocess.check_output(['git','rev-parse','--show-toplevel'],text=True).strip()
    subprocess.run(['git','-C',git_root,'archive','--format=tar','--output',str(tar),sha],check=True)
    shutil.unpack_archive(tar,snapshot,filter='data')
    for command in [['sha256sum','-c','SHA256SUMS'],[sys.executable,'-B','tools/build.py'],
                    [sys.executable,'-B','tools/bench.py']]:
        subprocess.run(command,cwd=snapshot,check=True,stdout=subprocess.DEVNULL)
    for name,checksum in expected.items():
        assert hashlib.sha256((snapshot/'dist'/name).read_bytes()).hexdigest()==checksum,name
        print('restored',name,checksum)
