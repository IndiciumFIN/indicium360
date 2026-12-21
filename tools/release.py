"""Release preflight only. Does not publish or write evidence."""
import hashlib,sys,subprocess
from pathlib import Path
from catalog import read, require, ROOT

def release(directory):
    subprocess.run([sys.executable,'-B','gestao/validar.py'],cwd=ROOT,check=True)
    gates=read('gestao/registros/gates.json')
    require(all(g['Status']=='APROVADO' for g in gates),'G1–G4 pendentes')
    evidence=Path(directory).resolve(strict=True)
    require(evidence.is_dir() and not evidence.is_relative_to(ROOT),'Usar pasta externa')
    rows=read('gestao/registros/g2_casos.json')+read('gestao/registros/ensaios.json')
    require(len(rows)==329,'Casos incompletos')
    for row in rows:
        ref=Path(row['Arquivo evidência'])
        require(not ref.is_absolute() and '..' not in ref.parts,'Referência inválida')
        p=(evidence/ref).resolve(strict=True)
        require(p.is_relative_to(evidence) and p.is_file() and p.stat().st_size>0,'Arquivo inválido')
        with p.open('rb') as f:
            require(hashlib.file_digest(f,'sha256').hexdigest()==row['SHA256'].lower(),row['Caso ID'])
    require(all(x['estado']=='CONCLUIDO' for x in read('gestao/entregas.json')
                if int(x['id'][1:])<=10),'Aceites E01–E10 incompletos')
    print('Evidências conferidas. Decisão humana de distribuição necessária.')

if __name__=='__main__':
    try:
        release(sys.argv[1])
    except (ValueError,OSError,IndexError,subprocess.CalledProcessError) as e:
        sys.exit('BLOQUEADO · '+(str(e) if isinstance(e,ValueError) else 'verifique registros e pasta externa'))
