"""Validate an exported private observation session without writing into Git."""
import hashlib,json,sys
from pathlib import Path
from catalog import ROOT,require,read

def verify(session,folder):
    folder=folder.resolve(strict=True)
    require(folder.is_dir() and not folder.is_relative_to(ROOT),'Pasta de anexos deve ser externa')
    require(not session.resolve(strict=True).is_relative_to(ROOT),'Sessão deve ser externa')
    rows=json.loads(session.read_text(encoding='utf8'))
    expected={}
    for phase in ('g2','g3','g4'):
        for case in read('gestao/registros/'+phase+'_casos.json'):
            expected[case.get('id') or case['Caso ID']]=(case.get('atalho') or case['Atalho ID'],case.get('ambiente') or case['Ambiente'])
    seen=set()
    profiles={'E01':'pt-BR / ABNT2','E02':'en-US / US','E03':'pt-BR / US','E04':'en-US / ABNT2'}
    require(isinstance(rows,list) and rows,'Sessão vazia')
    for row in rows:
        k=row['Caso ID']
        require(k in expected and k not in seen,'Caso desconhecido ou repetido')
        seen.add(k)
        sid,env=expected[k]
        require(row['Atalho ID']==sid and row['Ambiente']==profiles[env],k)
        require(row['Status funcional'] in ('PASSOU','FALHOU','BLOQUEADO'),k)
        require(all(row[n].strip() for n in ('Executor','Versão/build','Resultado observado')),k)
        path=(folder/row['Arquivo evidência']).resolve(strict=True)
        require(path.is_relative_to(folder) and path.stem==k and path.is_file() and 0<path.stat().st_size<=20971520,k)
        require(hashlib.sha256(path.read_bytes()).hexdigest()==row['SHA256'],k)
    return len(seen)

if __name__=='__main__':
    print(verify(Path(sys.argv[1]),Path(sys.argv[2])),'registros conferidos sem alterar aprovação')
