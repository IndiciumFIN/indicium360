"""Compose all six test groups for local observation capture."""
from catalog import ROOT,require
from catalog import read
import json,hashlib,base64,subprocess,sys

groups={}
for g,envs in [('G2',['E01','E02']),('G3',['E01','E02']),('G4',['E03','E04'])]:
    for env in envs:
        lines=subprocess.check_output([sys.executable,'-B','tools/session.py',g,env],cwd=ROOT)
        groups[g+' / '+env]=[json.loads(x) for x in lines.splitlines()]
ids=[r['Caso ID'] for batch in groups.values() for r in batch]
require(len(set(ids))==len(ids)==346,'Test matrix')
payload=json.dumps(groups,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')
notes={}
for r in read('gestao/registros/riscos.json'):
    item=r['Revisão técnica']
    notes.setdefault(r['Atalho'],[]).append(item['constatação']+' '+item['ensaio'])
for sid,note in read('gestao/revisao-r4.json')['faixa'].items():
    notes.setdefault(sid,[]).append(note)
js='const notes='+json.dumps(notes,ensure_ascii=False).replace('<',r'\u003c')+';const batches='+payload+';\n'+(ROOT/'platform/bench.js').read_text()
digest=base64.b64encode(hashlib.sha256(js.encode()).digest()).decode()
page=(ROOT/'platform/bench.html').read_text().replace('@HASH@',digest).replace('@SCRIPT@',js)
(ROOT/'dist').mkdir(exist_ok=True)
(ROOT/'dist/bench.html').write_bytes(page.encode())
print(len(ids),'cases',hashlib.sha256(page.encode()).hexdigest())
