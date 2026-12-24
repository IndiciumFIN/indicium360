"""Execute com Python 3.10+ na raiz do projeto."""
import json
import re
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
base = root / "gestao"


def exigir(ok, detalhe):
    if not ok:
        raise ValueError(detalhe)


def ler(nome):
    return json.loads((base / (nome + ".json")).read_text(encoding="utf-8"))


def indexar(linhas, chave):
    indice = {x[chave]: x for x in linhas}
    exigir(indice and len(indice) == len(linhas), f"Lista vazia ou ID duplicado em {chave}")
    return indice


for p in (base, root / "homologacao"):
    for f in p.rglob("*"):
        exigir(f.suffix.lower() not in {".xls", ".xlsx", ".xlsb", ".xlsm", ".ods"}, str(f))

itens = indexar(ler("entregas"), "id")
exigir(set(itens)=={f"E{i:02}" for i in range(1,13)}, "Escopo E01–E12")
exigir(all(type(t.get("peso_pct")) is int and t["peso_pct"]>0 for t in itens.values())
       and sum(t["peso_pct"] for t in itens.values())==100, "Pesos inválidos")
vistos = set()
for codigo, item in itens.items():
    exigir(set(item["depende"]) <= vistos, f"Dependência ausente ou fora de ordem em {codigo}")
    exigir(item["estado"] in {"PENDENTE", "EM_CURSO", "BLOQUEADO", "CONCLUIDO"}, codigo)
    exigir(item["prioridade"] in {"P0","P1","P2"} and all(item[k] for k in
            ("responsavel", "aceite", "entrega")), codigo)
    if item["estado"] == "CONCLUIDO":
        ref = item.get("evidencia")
        exigir(isinstance(ref, str) and ref.strip(), "Evidência ausente em "+codigo)
        nome, sep, ancora = ref.partition("#")
        caminho = (root / nome).resolve()
        exigir(caminho.is_relative_to(root) and caminho.is_file(), "Arquivo de evidência inválido em "+codigo)
        if sep:
            exigir(ancora == codigo.lower() and f"## {codigo}" in caminho.read_text(encoding="utf8").splitlines(),
                   "Seção de evidência inválida em "+codigo)
        exigir(all(itens[d]["estado"] == "CONCLUIDO"
               for d in item["depende"]), f"Conclusão sem evidência ou dependência em {codigo}")
    vistos.add(codigo)


# Reconciliar as duas matrizes sem alterar critérios de aceite ou gates.
sys.path.insert(0, str(root / "tools"))
import atividades as controle
registro_tecnico = controle.ler(root / "gestao/registros/execucao_tecnica.json")
ativ, grupos = controle.validar(ler("atividades"), list(itens.values()), root, tecnico=registro_tecnico)
tecnico = controle.validar_execucao_tecnica(ativ, registro_tecnico)
for entrega in controle.consolidar_entregas(ativ, list(itens.values()), grupos, tecnico):
    print("Reconciliação", entrega["id"], "formal:", entrega["estado_formal"],
          "técnicas abertas:", len(entrega["tecnicas_abertas"]),
          "homologações abertas:", len(entrega["homologacoes_abertas"]))

g1 = indexar(ler("registros/matriz_g1"), "Verificação")
riscos = indexar(ler("registros/riscos"), "ID")
for risk in riscos.values():
    review=risk.get('Revisão técnica',{})
    exigir(all(isinstance(review.get(k),str) and review[k].strip()
               for k in ('tema','constatação','ensaio','data','proposta')),risk['ID'])
    exigir(review['proposta']=='ENCAMINHADO_G2' and 'support.microsoft.com' in risk['Fontes'],risk['ID'])
casos = indexar(ler("registros/g2_casos"), "Caso ID")
gates = indexar(ler("registros/gates"), "Gate")
ids = {f"SCT-XLS-WIN-{i:03d}" for i in range(1,74)}
exigir(len(g1) == 146 and {(x["ID atalho"], x["Idioma"]) for x in g1.values()}
       == {(i, l) for i in ids for l in ("pt-BR", "en-US")}, "Matriz documental incompleta")
exigir(set(gates) == {"G1","G2","G3","G4"}, "Gates")
exigir({x["Atalho"] for x in riscos.values()} <= {x["Atalho ID"] for x in casos.values()}, "Risco sem caso")
origem = ler("origem/v0.5.0")["abas"]
for aba, dados in [("RISCOS", riscos), ("G2_CASOS", casos), ("MATRIZ_G1", g1)]:
    exigir({r[0] for r in origem[aba][1:]} <= dados.keys(), aba + " perdeu IDs")
exigir({x["Ambiente"] for x in casos.values() if x["Atalho ID"].endswith("061")} == {"E01","E02"}, "Ctrl+F5")
for codigo, x in casos.items():
    exigir(x["Atalho ID"] in ids and x["Ambiente"] in {"E01", "E02"}, codigo)
    exigir(x["Status funcional"] in {"PENDENTE","PASSOU","FALHOU","BLOQUEADO"}, codigo)
    if x["Status funcional"] != "PENDENTE":
        exigir(all(x[k] for k in ("Executor","Versão/build","Resultado observado","Arquivo evidência"))
               and re.fullmatch("[a-fA-F0-9]{64}", x["SHA256"] or ""), codigo + " sem evidência")
aprovados = sum(x["Status funcional"] == "PASSOU" for x in casos.values())
print("G2 registrados:", sum(x["Status funcional"] != "PENDENTE" for x in casos.values()),
      "aprovados:", aprovados, "total:", len(casos), "riscos:", len(riscos))
catalogo=indexar(json.loads((root/'products/shortcuts/shortcuts.json').read_text()),'id')
exigir(set(catalogo)==ids,'Catálogo divergente')
for doc in g1.values():
    x=catalogo[doc['ID atalho']]
    exigir(doc['Tecla US']==x['keys_display'] and doc['Ação']==x['title_pt_br'],doc['Verificação'])
    exigir(doc['Fonte oficial Microsoft'].startswith('https://support.microsoft.com/'),doc['Verificação'])

def comprovar(linha):
    exigir(re.fullmatch(re.escape(linha['Caso ID'])+r'(?:\.[a-zA-Z0-9]{1,10})?',linha.get('Arquivo evidência') or ''),'Nome do anexo')
    for k in ('Executor','Versão/build','Resultado observado','Arquivo evidência'):
        exigir(isinstance(linha.get(k),str) and linha[k].strip(),k)
    exigir(re.fullmatch(r'[a-fA-F0-9]{64}',linha['SHA256'] or ''),'Hash inválido')

originais=origem['G2_CASOS']
for r in originais[1:]:
    exigir([casos[r[0]][k] for k in originais[0][:9]]==r[:9],r[0]+' diverge do roteiro original')
for env in ('E01','E02'):
    novo=casos['CTX-'+env+'-061']
    exigir(novo['Ambiente']==env and novo['Atalho ID']=='SCT-XLS-WIN-061',env)
for linha in casos.values():
    if linha['Status funcional']!='PENDENTE':
        comprovar(linha)
exigir(len(casos)==54,'Piloto')
revisao=ler('revisao-r4')
exigir('CTX-004' in revisao['reservados'] and 'CTX-004' not in casos,'ID reservado')
for env in ('E01','E02'):
    grupo={k:v for k,v in casos.items() if v['Ambiente']==env}
    exigir(len(grupo)==27 and sum(x["Tipo"]=="BASICO" for x in grupo.values())==15
           and sum(x["Tipo"]=="CONTEXTO" for x in grupo.values())==12, "Composição G2 "+env)
    for numero in ('001','002','003','005','006'):
        ref=casos['CTX-'+numero]
        par=grupo[('CTX-' if env=='E01' else 'CTX-E02-')+numero]
        contexto=ref['Contexto']
        if env=='E02':
            contexto=contexto.replace('PT-BR','EN-US').replace('ABNT2','US')
        exigir(par['Contexto']==contexto and all(ref[k]==par[k] for k in ('Atalho ID','Teclas US')),numero)
    for n,key in enumerate('HNAMWR',67):
        linha=grupo[f'RIB-{env}-{n:03}']
        sid=f'SCT-XLS-WIN-{n:03}'
        exigir(linha['Atalho ID']==sid and linha['Teclas US']=='Alt+'+key and
               linha['Contexto']==revisao['faixa'][sid],sid)
ambientes={'G3':('E01','E02'),'G4':('E03','E04')}
planos={}
for gate, perfis in ambientes.items():
    plano=indexar(ler('registros/'+gate.lower()+'_casos'),'id')
    exigir(len(plano)==146 and {(c['atalho'],c['ambiente']) for c in plano.values()}
           == {(i,p) for i in ids for p in perfis},gate)
    for chave,c in plano.items():
        idioma='pt-BR' if c['ambiente'] in ('E01','E03') else 'en-US'
        exigir(chave==gate+'-'+c['ambiente']+'-'+c['atalho'][-3:],chave)
        doc=g1[c['documento']]
        exigir(doc['ID atalho']==c['atalho'] and doc['Idioma']==idioma,chave)
    planos[gate]=plano
resultados={}
for linha in ler('registros/ensaios'):
    k=linha['Caso ID']
    exigir(k in planos.get(k[:2],{}) and k not in resultados,k)
    caso=planos[k[:2]][k]
    exigir(linha.get('Atalho ID')==caso['atalho'] and linha.get('Ambiente')==caso['ambiente'],k)
    exigir(linha['Status funcional'] in {'PASSOU','FALHOU','BLOQUEADO'},k)
    comprovar(linha)
    resultados[k]=linha
for i in range(1,5):
    key=f'G{i}'
    g=gates[key]
    exigir(g['Status'] in {'PENDENTE','BLOQUEADO','APROVADO'},key)
    linhas=casos if i==2 else {k:v for k,v in resultados.items() if k.startswith(key+'-')}
    if g['Status']=='APROVADO':
        exigir(all(isinstance(g[c],str) and g[c].strip() for c in ('Aprovação','Evidência')) and (i==1 or gates[f'G{i-1}']['Status']=='APROVADO'),key)
        if i==1:
            exigir(all(g['Aprovação'].strip().casefold()!=str(r.get('Responsável','')).strip().casefold()
                       for r in riscos.values()),'Autoaprovação G1')
            exigir(all(x['Decisão'] in ('RESOLVIDO','ENCAMINHADO_G2') and all(isinstance(x.get(c),str) and x[c].strip() for c in ('Parecer','Responsável','Evidência')) for x in riscos.values()),key)
        else:
            exigir(len(linhas)==(54 if i==2 else 146) and all(
                   x['Status funcional']=='PASSOU' for x in linhas.values()),key)
            exigir(all(g['Aprovação'].strip().casefold()!=x['Executor'].strip().casefold()
                       for x in linhas.values()),'Autoaprovação')
    exigir(itens[f'E0{i+3}']['estado']!='CONCLUIDO' or g['Status']=='APROVADO',key)
    print(key,g['Status'],len(linhas) if i>2 else '')

basicos=sum(x["Tipo"]=="BASICO" for x in casos.values())
contextos=len(casos)-basicos
exigir(f"{basicos} testes básicos e {contextos} contextuais" in itens["E05"]["entrega"]
       and f"{len(casos)} resultados aprovados" in itens["E05"]["aceite"],"Descrição E05 divergente")
fechadas=[t for t in itens.values() if t["estado"]=="CONCLUIDO"]
print("Entregas concluídas no plano:",len(fechadas),"/",len(itens),f"({len(fechadas)/len(itens):.2%})")
print("Completude ponderada:",str(sum(t["peso_pct"] for t in fechadas))+"%",
      "·",", ".join(t["id"] for t in fechadas))
print("G2 básicos e contextuais:",basicos,contextos)
