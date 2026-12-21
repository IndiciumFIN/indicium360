"""Print a private test run sheet as JSONL on stdout. Never modifies the repository."""
import argparse
import json
from catalog import read,indexed,require

profiles={'E01':'pt-BR / ABNT2','E02':'en-US / US','E03':'pt-BR / US','E04':'en-US / ABNT2'}
parser=argparse.ArgumentParser()
parser.add_argument('gate',choices=['G2','G3','G4'])
parser.add_argument('profile',choices=list(profiles))
args=parser.parse_args()
g=args.gate
require((g=='G4')==(args.profile in ['E03','E04']),'Combinação de ambiente e etapa inválida')
docs=indexed(read('gestao/registros/matriz_g1.json'),'Verificação')
risks=read('gestao/registros/riscos.json')
for row in read('gestao/registros/'+g.lower()+'_casos.json'):
    env=row.get('ambiente') or row['Ambiente']
    if env!=args.profile:
        continue
    sid=row.get('atalho') or row['Atalho ID']
    r=docs['G1-'+sid+'-'+profiles[env].split()[0]]
    print(json.dumps({'Caso ID':row.get('id') or row['Caso ID'],'Ambiente':profiles[env],
                      'Atalho ID':sid,'Ação':r['Ação'],'Referência documental':r['Tecla na fonte'],
                      'Contexto':row.get('Contexto') or r['Observação'],
                      'Riscos':[v['Tratamento'] for v in risks if v['Atalho']==sid],
                      'Status funcional':'PENDENTE','Executor':None,'Versão/build':None,
                      'Resultado observado':None,'Arquivo evidência':None,'SHA256':None},ensure_ascii=False))
