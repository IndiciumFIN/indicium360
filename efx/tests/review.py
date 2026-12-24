"""Independent exercise answers and synthetic G1 decisions in a disposable copy."""
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

payments = [('TI',100),('RH',80),('TI',50)]
titles = [('SP','Aberto'),('SP','Pago'),('RJ','Aberto')]
differences = [0,10,-10]
entries = [('A',25),('A',35),('B',10)]
expected = {
    'FX01': sum(v for cc,v in payments if cc=='TI'),
    'FX02': titles.count(('SP','Aberto')),
    'PQ01': sum(v!=0 for v in differences),
    'PQ02': sum(v for account,v in entries if account=='A'),
}
lessons=json.loads(Path('products/learning/lessons.json').read_text())
if len(lessons)!=4 or {x['id']:x['answer'] for x in lessons}!={k:str(v) for k,v in expected.items()}:
    raise ValueError('Respostas dos exercícios divergentes')
print('4 independent exercise answers checked')

with tempfile.TemporaryDirectory() as d:
    sandbox=Path(d)
    # Preserve the full evidence graph in the disposable fixture.
    shutil.copytree(Path.cwd(), sandbox, dirs_exist_ok=True,
                    ignore=shutil.ignore_patterns('.git', '.venv', 'node_modules', '__pycache__'))

    files=sandbox/'gestao/registros'
    risks=json.loads((files/'riscos.json').read_text())
    gates=json.loads((files/'gates.json').read_text())
    gate=next(x for x in gates if x['Gate']=='G1')
    gate.update({'Status':'APROVADO','Aprovação':'revisor','Evidência':'teste'})
    for risk in risks:
        risk.update({'Decisão':'ENCAMINHADO_G2','Responsável':'autor',
                     'Parecer':'simulação','Evidência':'teste'})

    def exercise(error=None):
        for name,data in [('gates',gates),('riscos',risks)]:
            (files/(name+'.json')).write_text(json.dumps(data))
        p=subprocess.run([sys.executable,'-B','gestao/validar.py'],cwd=d,capture_output=True,text=True)
        if (not error and p.returncode) or (error and (not p.returncode or error not in p.stderr)):
            raise AssertionError(p.stderr or 'Falso aceite')

    exercise()
    risks[-1]['Responsável']=' REVISOR '
    exercise('Autoaprovação G1')
    risks[-1]['Responsável']='autor'
    risks[0]['Parecer']=' '
    exercise('ValueError: G1')
    risks[0]['Parecer']='teste'
    gate['Evidência']=None
    exercise('ValueError: G1')
    print('G1 synthetic review accepted, self-review and two incomplete approvals rejected')

    gate['Status']='PENDENTE'
    plan=sandbox/'gestao/entregas.json'
    original=plan.read_text()
    for field,value,error in [('peso_pct',0,'Pesos inválidos'),('peso_pct',True,'Pesos inválidos'),
                              ('peso_pct',11,'Pesos inválidos'),('entrega','30 testes básicos e sete contextuais','Descrição E05')]:
        items=json.loads(original)
        next(t for t in items if t['id']=='E05')[field]=value
        plan.write_text(json.dumps(items))
        exercise(error)
    for ref, error in [('docs/ausente.md#e01','Arquivo de evidência'),
                       ('docs/execucao.md#e09','Seção de evidência'),
                       ('../externo.md','Arquivo de evidência')]:
        items=json.loads(original)
        next(t for t in items if t['id']=='E01')['evidencia']=ref
        plan.write_text(json.dumps(items))
        exercise(error)
    plan.write_text(original)
    doc=sandbox/'docs/execucao.md'
    text=doc.read_text()
    doc.write_text(text.replace('## E01','## Removida'))
    exercise('Seção de evidência')
    doc.write_text(text)
    exercise()
    print('Evidence file and section checks passed')
print('Invalid weights and stale G2 description rejected')
