import json,sys,subprocess,tempfile,shutil,copy,hashlib,base64
from pathlib import Path
sys.path.insert(0,'tools')
from catalog import compile_catalog,load,read,ROOT,archive,require
archive()
data=load()
for table in ('shortcuts','actions'):
    for row in data[table]:
        state=row['governance'].pop('status')
        rows=compile_catalog(data)
        require(len(rows)==72 and all(row['id'] not in [x['id'],x['action'],*x['related']] for x in rows),row['id'])
        row['governance']['status']=state
for table,key in [('bindings','action_ref'),('bindings','evidence_ref'),('bindings','key_sequence_ref'),
                  ('localized_variants','keys_display'),('sources','url')]:
    bad=copy.deepcopy(data)
    bad[table][0][key]='invalid'
    try:
        compile_catalog(bad)
    except (ValueError,KeyError):
        continue
    raise ValueError(table)
print('146 status omissions and 5 broken contracts rejected')
page=Path('dist/index.html').read_text()
script=page.split('<script>')[1].split('</script>')[0]
require(base64.b64encode(hashlib.sha256(script.encode()).digest()).decode() in page, 'CSP')
for fragment in ['innerHTML','eval(','fetch(','localStorage','XMLHttpRequest','sendBeacon','document.cookie']:
    require(fragment not in script,fragment)
for f in ['g2_casos','g3_casos','g4_casos','gates','matriz_g1']:
    with tempfile.TemporaryDirectory() as d:
        for folder in ['gestao','products']:
            shutil.copytree(folder,Path(d)/folder)
        p=Path(d)/'gestao/registros'/(f+'.json')
        a=json.loads(p.read_text())
        if f=='gates':
            a[0].update({'Status':'APROVADO','Aprovação':'teste','Evidência':'teste'})
        else:
            a.pop()
        p.write_text(json.dumps(a))
        r=subprocess.run([sys.executable,'gestao/validar.py'],cwd=d,capture_output=True)
        require(r.returncode!=0 and b'ValueError' in r.stderr,f)
print('5 invalid control changes rejected')

from verify_session import verify
with tempfile.TemporaryDirectory() as d:
    folder=Path(d)
    case=read('gestao/registros/g2_casos.json')[0]
    f=folder/(case['Caso ID']+'.txt')
    f.write_text('synthetic fixture')
    sample=folder/'fixture.json'
    row=dict(case,Ambiente='pt-BR / ABNT2',Executor='TEST',SHA256=hashlib.sha256(f.read_bytes()).hexdigest())
    row.update({'Versão/build':'synthetic','Status funcional':'BLOQUEADO',
                'Resultado observado':'synthetic','Arquivo evidência':f.name})
    sample.write_text(json.dumps([row]))
    require(verify(sample,folder)==1,'synthetic record')
    f.write_text('tampered fixture')
    try:
        verify(sample,folder)
    except ValueError:
        pass
    else:
        raise ValueError('changed attachment')
print('Session verifier: synthetic file accepted and modification rejected')

from evidence import attachment
with tempfile.TemporaryDirectory() as d:
    folder=Path(d)
    original=folder/'CASO-A.txt'
    original.write_text('fixture')
    row={'Caso ID':'CASO-A','Arquivo evidência':original.name,
         'SHA256':hashlib.sha256(original.read_bytes()).hexdigest()}
    attachment(folder,row)
    for invalid in ['../CASO-A.txt','CASO-B.txt',str(original),'CASO-A.dll.exe']:
        try:
            attachment(folder,dict(row,**{'Arquivo evidência':invalid}))
        except ValueError:
            continue
        raise AssertionError(invalid)
    moved=original.rename(folder/'moved')
    original.symlink_to(moved)
    try:
        attachment(folder,row)
    except ValueError:
        pass
    else:
        raise AssertionError('symbolic link')
print('Evidence: 4 invalid names and symbolic link rejected')
