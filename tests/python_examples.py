"""Smoke test of the reviewed original examples with synthetic local inputs."""
import hashlib,json,sys,tempfile,subprocess,os
from pathlib import Path

catalog=Path('products/python/finance_python_core_catalog.v1.0.0.json')
if os.name!='posix' or hashlib.sha256(catalog.read_bytes()).hexdigest()!='3de9bcc9ec25f7bc1d96311a09785ff8c6d3059897404ddceefe7d0ef7e9b4d8':
    raise SystemExit('Requires reviewed snapshot on Linux')
items=json.loads(catalog.read_text())['items']
for x in items:
    with tempfile.TemporaryDirectory() as d:
        root=Path(d)
        (root/'premissas.json').write_text('{"taxa_cambio":5.1}')
        (root/'relatorio.xlsx').write_bytes(b'fixture-for-stat-only')
        (root/r'C:\Finance\Input').mkdir()
        (root/r'C:\Finance\Input'/'mock.xlsx').touch()
        p=subprocess.run([sys.executable,'-IS','-c',x['python']['code_example']],cwd=root,
                         env={'FIN_ENV':'TEST'},capture_output=True,timeout=4)
        if p.returncode:
            raise RuntimeError((x['canonical_id'],p.stderr[-300:]))
print(len(items),'examples ran with synthetic inputs')
