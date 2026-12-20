"""Validação local e em PR, biblioteca padrão Python 3.10+."""
import csv
import hashlib
import json
import subprocess
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]


def check(ok, message):
    if not ok:
        raise ValueError(message)


def read(name):
    return json.loads((root/name).read_text(encoding='utf8'))


def validate(tasks):
    done, seen = set(), set()
    ancestors = {}
    for t in tasks:
        code = t['id']
        deps = set(t['depende'])
        check(code not in seen and deps <= seen, code)
        check(t['estado'] in ('PENDENTE','EM_CURSO','BLOQUEADO','CONCLUIDO'), code)
        check(all(t[k] for k in ['responsavel','entrega','aceite']), code)
        if t['estado'] in ('EM_CURSO','CONCLUIDO'):
            check(deps <= done, code)
        if t['estado'] == 'CONCLUIDO':
            check(t['evidencia'], code)
            done.add(code)
        ancestors[code] = deps.union(*(ancestors[d] for d in deps))
        if code.startswith('A'):
            check('H07' in ancestors[code], code)
        if code.startswith('B'):
            check('A03' in ancestors[code], code)
        if code.startswith('C'):
            check({'B01','B02','B03','B04','B05'} <= ancestors[code], code)
        if code.startswith(('D','E','F')):
            check({'C04','C05','C07'} <= ancestors[code], code)
        if code.startswith('E'):
            check('D02' in ancestors[code],code)
        if t['estado']=='CONCLUIDO' and code in {'A03','C07','D02'}:
            check(t.get('revisor') and t.get('executor') and t['revisor']!=t['executor'],code)
        seen.add(code)
    return len(done)


def main():
    subprocess.run([sys.executable,'tools/inventario.py'],cwd=root,check=True)
    for name,count in [('main',281),('base',45),('head',51)]:
        with (root/'gestao'/f'inventario-{name}.tsv').open(encoding='utf8') as f:
            rows=list(csv.DictReader(f,delimiter='\t'))
        check(len(rows)==len({x['origem'] for x in rows})==count,name)
        check(sum(x['classe']=='ERRO_500' for x in rows)==11,name)
        for x in rows:
            check(x['classe'] in {'PRESERVADO','ERRO_500','DUPLICATA','DESATUALIZADO','INUTIL','PASTA_ERRADA'},x)
            if x['tipo']=='file' and x['origem'].startswith('sistema-contabil-financeiro/'):
                data=(root/x['destino']).read_bytes()
                oid=hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()
                check(oid==x['git_sha'],x['origem'])
    catalog=read('gestao/arquitetura.json')
    for group,count in [('platform',9),('products',13),('support',4)]:
        paths={x['caminho'] for x in catalog.values() if x['caminho'].startswith(group+'/')}
        check(len(paths)==count and all((root/p/'README.md').is_file() for p in paths),group)
    for item in catalog.values():
        check(all(catalog[k]['caminho'].startswith('platform/') for k in item['camadas']),item)
    tasks=read('gestao/entregas.json')
    check({t['id'] for t in tasks}=={k+f'{i:02}' for k,n in zip('HABCDEF',[7,3,5,7,2,10,7]) for i in range(1,n+1)},'Escopo')
    print('Entregas com evidência declarada',validate(tasks),'/',len(tasks))
    print('Higiene verificada. Homologação independente pendente.')


if __name__=='__main__':
    main()
