"""Testa as regras do controle de atividades com dados sintéticos. Somente biblioteca padrão."""
import copy
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import atividades as t

ROOT = t.ROOT
DADOS = t.ler(ROOT / t.ATIVIDADES)
ENTREGAS = t.ler(ROOT / 'gestao/entregas.json')
falhas = []
CAT = 'products/python/finance_python_core_catalog.v1.0.0.json'


def deve_falhar(nome, fn):
    try:
        fn()
    except ValueError:
        return
    falhas.append(nome)


def deve_passar(nome, fn):
    try:
        fn()
    except ValueError as e:
        falhas.append(f'{nome}: {e}')


def novo():
    return copy.deepcopy(DADOS)


def ativ(d, i):
    return next(a for a in d['atividades'] if a['id'] == i)


def corpo(ids, ia=False):
    marca = ia if isinstance(ia, str) else 'parcialmente'
    return f"Atividade: {ids}\n" + (f'- [x] Produzido {marca} com IA\n' if ia else '- [x] Sem uso de IA\n')


deve_passar('matriz atual', lambda: t.validar(novo(), ENTREGAS))

import copy as _c
en = _c.deepcopy(ENTREGAS); en[0]['peso_pct'] = 9
deve_falhar('pesos não somam 100', lambda: t.validar(novo(), en))
en = _c.deepcopy(ENTREGAS); en[0]['peso_pct'] = True
deve_falhar('peso booleano', lambda: t.validar(novo(), en))

d = novo(); ativ(d, 'A-E04-02').update(estado='CONCLUIDO', evidencia=['registro:G1'])
deve_falhar('humana concluída sem executor e aprovador', lambda: t.validar(d, ENTREGAS))

d = novo(); ativ(d, 'A-E04-02').update(estado='CONCLUIDO', evidencia=['registro:G1'], executado_por='ana', aprovado_por='Ana')
deve_falhar('autoaprovação', lambda: t.validar(d, ENTREGAS))

d = novo(); ativ(d, 'A-E04-02').update(estado='CONCLUIDO', evidencia=['registro:G1'], executado_por='ana', aprovado_por='bruno')
deve_passar('humana com aprovador distinto', lambda: t.validar(d, ENTREGAS))

d = novo(); ativ(d, 'A-E12-01').update(estado='CONCLUIDO', evidencia=[])
deve_falhar('concluída sem evidência', lambda: t.validar(d, ENTREGAS))

d = novo(); ativ(d, 'A-E12-01').update(estado='CONCLUIDO', evidencia=['arquivo:nao/existe.json'])
deve_falhar('evidência aponta arquivo inexistente', lambda: t.validar(d, ENTREGAS))

d = novo(); ativ(d, 'A-E05-03').update(estado='EM_CURSO')
deve_falhar('execução sem dependência concluída', lambda: t.validar(d, ENTREGAS))

d = novo(); ativ(d, 'A-E01-01')['depende'] = ['A-E01-01']
deve_falhar('dependência de si mesma', lambda: t.validar(d, ENTREGAS))

d = novo(); ativ(d, 'A-E01-01')['camadas'] = ['XX']
deve_falhar('camada inexistente', lambda: t.validar(d, ENTREGAS))

# Regras do PR
head = novo(); ativ(head, 'A-E12-01').update(estado='EM_CURSO')
deve_passar('PR válido', lambda: t.verificar_pr(head, DADOS, corpo('A-E12-01'), [CAT, 'gestao/atividades.json']))
deve_falhar('PR sem atividade', lambda: t.verificar_pr(head, DADOS, 'sem citar', [CAT]))
deve_falhar('PR cita atividade inexistente', lambda: t.verificar_pr(head, DADOS, corpo('A-E99-01'), []))
deve_falhar('PR fora do escopo', lambda: t.verificar_pr(head, DADOS, corpo('A-E12-01'), ['tools/build.py']))
d = novo(); ativ(d, 'A-E12-01').update(estado='PENDENTE', evidencia=[])
deve_falhar('PR cita atividade pendente', lambda: t.verificar_pr(d, DADOS, corpo('A-E12-01'), [CAT]))
h2 = novo(); ativ(h2, 'A-E12-01').update(estado='EM_CURSO'); ativ(h2, 'A-E08-02').update(estado='EM_CURSO')
deve_falhar('PR altera atividade não citada', lambda: t.verificar_pr(h2, DADOS, corpo('A-E12-01'), [CAT]))

h3 = novo(); ativ(h3, 'A-E04-02').update(estado='CONCLUIDO', evidencia=['registro:G1'], executado_por='ana', aprovado_por='bruno')
deve_passar('PR humano conclui atividade humana', lambda: t.verificar_pr(h3, DADOS, corpo('A-E04-02'), [t.ATIVIDADES, 'gestao/registros/riscos.json']))
deve_falhar('PR com IA conclui atividade humana', lambda: t.verificar_pr(h3, DADOS, corpo('A-E04-02', True), [t.ATIVIDADES]))
deve_falhar('declaração totalmente com IA é reconhecida', lambda: t.verificar_pr(h3, DADOS, corpo('A-E04-02', 'totalmente'), [t.ATIVIDADES]))
deve_passar('declaração desmarcada não vale como IA', lambda: t.verificar_pr(head, DADOS, 'Atividade: A-E12-01\n- [ ] Produzido totalmente com IA\n', [CAT]))
deve_falhar('PR com IA altera registros protegidos', lambda: t.verificar_pr(h3, DADOS, corpo('A-E04-02', True), ['gestao/registros/riscos.json']))

h4 = novo(); ativ(h4, 'A-E12-01').update(estado='EM_CURSO', criterio='Texto qualquer')
deve_falhar('PR com IA enfraquece critério', lambda: t.verificar_pr(h4, DADOS, corpo('A-E12-01', True), [t.ATIVIDADES]))
h5 = novo(); ativ(h5, 'A-E12-01').update(estado='EM_CURSO'); en5 = _c.deepcopy(ENTREGAS); en5[0]['peso_pct'] = 7; en5[1]['peso_pct'] = 8
deve_falhar('PR com IA altera peso_pct', lambda: t.verificar_pr(h5, DADOS, corpo('A-E12-01', True), [t.ATIVIDADES, 'gestao/entregas.json'], en5, ENTREGAS))
deve_passar('PR com IA sem mexer nos pesos', lambda: t.verificar_pr(h5, DADOS, corpo('A-E12-01', True), [t.ATIVIDADES], ENTREGAS, ENTREGAS))
deve_passar('PR com IA atualiza atividade de IA', lambda: t.verificar_pr(head, DADOS, corpo('A-E12-01', True), [CAT, t.ATIVIDADES]))
deve_passar('PR inicial sem base', lambda: t.verificar_pr(head, None, '', [t.ATIVIDADES, 'tools/atividades.py']))

deve_falhar('instalação com riscos', lambda: t.verificar_pr(head,None,'',[t.ATIVIDADES,'gestao/registros/riscos.json']))
deve_falhar('duas atividades', lambda: t.verificar_pr(head,DADOS,corpo('A-E12-01 A-E01-01'),[]))
removed=novo()
removed['atividades'].pop()
deve_falhar('remoção silenciosa', lambda: t.verificar_pr(removed,DADOS,corpo('A-E01-01'),[t.ATIVIDADES]))
fake=copy.deepcopy(head)
ativ(fake,'A-E12-01')['baseline']=True
deve_falhar('nova baseline',lambda: t.verificar_pr(fake,DADOS,corpo('A-E12-01'),[t.ATIVIDADES]))
d=novo()
ativ(d,'A-E01-01')['evidencia']=['arquivo:gestao']
deve_falhar('diretório como evidência', lambda: t.validar(d,ENTREGAS))

for field,value in [('executor','CI'),('escopo',['*']),('depende',['A-E01-01'])]:
    changed=copy.deepcopy(head)
    ativ(changed,'A-E12-01')[field]=value
    deve_falhar('IA altera '+field,lambda: t.verificar_pr(changed,DADOS,corpo('A-E12-01',True),[t.ATIVIDADES]))
deve_passar('instalação declarada com IA',lambda: t.verificar_pr(DADOS,None,'- [x] Produzido parcialmente com IA',[t.ATIVIDADES]))

d=novo()
d['pesos_entrega']={}
deve_falhar('segunda fonte de pesos',lambda: t.validar(d, ENTREGAS))
for ref in ['docs/execucao.md#e09','docs/ausente.md#e01','docs/execucao.md#']:
    invalid=copy.deepcopy(ENTREGAS)
    invalid[0]['evidencia']=ref
    deve_falhar('evidência de entrega incorreta',lambda: t.validar(novo(),invalid))
deve_falhar('pesos divergentes apesar de soma 100',lambda: t.verificar_pr(h5,DADOS,corpo('A-E12-01',True),[t.ATIVIDADES],en5,ENTREGAS))
# AUD-R14: aceite pendente não bloqueia execução; insumo real e aceite formal permanecem.
d = novo()
ativ(d, 'A-E05-02')['estado'] = 'EM_CURSO'
deve_passar('preparação de ambiente sem G1 aprovado', lambda: t.validar(d, ENTREGAS))
d = novo()
ativ(d, 'A-E05-02').update(estado='CONCLUIDO', evidencia=['registro:teste'],
                           executado_por='ana', aprovado_por='bruno')
deve_falhar('conclusão formal sem G1 aprovado', lambda: t.validar(d, ENTREGAS))
d = novo()
ix, grupos = t.validar(d, ENTREGAS)
fila = {x['id']: x for x in t.fila_tecnica(ix, ENTREGAS, grupos)}
if 'A-E04-04' not in fila['A-E05-02']['homologacao_pendente']:
    falhas.append('G1 pendente deve ser evidenciado')
if 'A-E05-02' not in fila['A-E05-03']['dependencias_tecnicas']:
    falhas.append('ambiente real continua dependência técnica')

# AUD-R16: precedência formal não deve contaminar dependências técnicas.
d = novo()
ativ(d, 'A-E05-02')['estado'] = 'EM_CURSO'
deve_passar('R16 ambiente sem aceite da entrega anterior', lambda: t.validar(d, ENTREGAS))
ix, grupos = t.validar(novo(), ENTREGAS)
resumo = t.consolidar_entregas(ix, ENTREGAS, grupos)
if len(resumo) != 12 or sum(x['tecnicas_total'] for x in resumo) != 30:
    falhas.append('R16 reconciliação de cobertura')
if sum(len(x['homologacoes_abertas']) for x in resumo) != sum(
        t.homologacao(a) and a['estado'] != 'CONCLUIDO' for a in ix.values()):
    falhas.append('R16 reconciliação de homologações')
en = copy.deepcopy(ENTREGAS)
next(e for e in en if e['id'] == 'E05').update(estado='CONCLUIDO', evidencia='docs/execucao.md')
deve_falhar('R16 entrega não conclui com atividades abertas', lambda: t.validar(novo(), en))
d = novo()
ativ(d, 'A-E05-02')['tipo_controle'] = 'INVALIDO'
deve_falhar('R16 classificação inválida', lambda: t.validar(d, ENTREGAS))

# AUD-R17: register técnico e independência das verticais.
registro = t.ler(ROOT / 'gestao/registros/execucao_tecnica.json')
ix, grupos = t.validar(novo(), ENTREGAS)
deve_passar('R17 register integral', lambda: t.validar_execucao_tecnica(ix, registro))
bad = copy.deepcopy(registro)
bad['atividades'].pop()
deve_falhar('R17 cobertura incompleta', lambda: t.validar_execucao_tecnica(ix, bad))
bad = copy.deepcopy(registro)
next(x for x in bad['atividades'] if x['id'] == 'A-E12-04').update(
    estado_tecnico='CONCLUIDO_TECNICAMENTE', evidencias=[])
deve_falhar('R17 conclusão sem evidência', lambda: t.validar_execucao_tecnica(ix, bad))
bad = copy.deepcopy(registro)
next(x for x in bad['atividades'] if x['id'] == 'A-E12-04').update(
    estado_tecnico='RESTRICAO_COMPROVADA', restricoes=[{'operacao':'teste'}])
deve_falhar('R17 restrição incompleta', lambda: t.validar_execucao_tecnica(ix, bad))
for i in ('A-E12-03', 'A-E12-04'):
    d = novo()
    ativ(d, i)['estado'] = 'EM_CURSO'
    deve_passar('R17 execução independente '+i, lambda: t.validar(d, ENTREGAS))
d = novo()
ativ(d, 'A-E06-01')['estado'] = 'EM_CURSO'
deve_falhar('R17 G3 exige ambiente preparado', lambda: t.validar(d, ENTREGAS))

# AUD-R19: synthetic fixture isolates weighting from live progress.
def test_progresso_tecnico():
    atividades = {
        'a': {'id':'a', 'tipo_controle':'EXECUCAO_TECNICA', 'estado':'PENDENTE'},
        'b': {'id':'b', 'tipo_controle':'EXECUCAO_TECNICA', 'estado':'PENDENTE'},
        'c': {'id':'c', 'tipo_controle':'HOMOLOGACAO', 'estado':'PENDENTE'},
        'd': {'id':'d', 'tipo_controle':'EXECUCAO_TECNICA', 'estado':'CONCLUIDO'}}
    entregas = [{'id':'E1','peso_pct':60}, {'id':'E2','peso_pct':30}, {'id':'E3','peso_pct':10}]
    grupos = {'E1':[atividades['a'],atividades['b']], 'E2':[atividades['c']], 'E3':[atividades['d']]}
    tecnico = {i:{'estado_tecnico':s} for i,s in (
        ('a','CONCLUIDO_TECNICAMENTE'),('b','PENDENTE_VERIFICACAO'),
        ('c','NAO_APLICAVEL'),('d','CONCLUIDO_COM_EVIDENCIA_HISTORICA'))}
    p = t.progresso_tecnico(atividades, entregas, grupos, tecnico)
    t.exigir(p['total']==3 and p['concluidos']==2, 'R19 denominador técnico')
    t.exigir(p['percentual_quantidade']==66.67 and p['percentual_ponderado']==57.14, 'R19 ponderação')
    t.exigir(p['peso_aplicavel']==70, 'R19 peso aplicável')
    t.exigir(p['entregas'][0]['concluidos_sem_aceite']==['a'], 'R19 aceite independente')
    t.exigir(atividades['a']['estado']=='PENDENTE', 'R19 não altera aceite')
    vazio = t.progresso_tecnico(atividades, entregas[1:2], grupos, tecnico)
    t.exigir(vazio['percentual_ponderado'] is None and vazio['percentual_quantidade'] is None, 'R19 denominador vazio')

deve_passar('R19 progresso técnico', test_progresso_tecnico)

# AUD-R19: technical completion releases execution, never formal acceptance.
d = novo()
ativ(d, 'A-E06-01')['estado'] = 'EM_CURSO'
reg = copy.deepcopy(registro)
for row in reg['atividades']:
    if row['id'] == 'A-E06-01':
        row['aceite_formal'] = 'EM_CURSO'
    if row['id'] == 'A-E05-02':
        row.update(estado_tecnico='CONCLUIDO_TECNICAMENTE', evidencias=['arquivo:tests/atividades.py'])
deve_passar('R19 dependência técnica comprovada', lambda: t.validar(d, ENTREGAS, tecnico=reg))
deve_falhar('R19 sem register não libera dependência', lambda: t.validar(d, ENTREGAS))
ix2, grupos2 = t.validar(d, ENTREGAS, tecnico=reg)
tech = t.validar_execucao_tecnica(ix2, reg)
fila2 = {x['id']: x for x in t.fila_tecnica(ix2, ENTREGAS, grupos2, tech)}
if 'A-E05-02' in fila2['A-E06-01']['dependencias_tecnicas'] or 'A-E05-02' not in fila2['A-E06-01']['dependencias_formais']:
    falhas.append('R19 separação de precedência')
d2 = copy.deepcopy(d)
ativ(d2, 'A-E06-01').update(estado='CONCLUIDO', evidencia=['registro:teste'], executado_por='ana', aprovado_por='bruno')
reg2 = copy.deepcopy(reg)
next(x for x in reg2['atividades'] if x['id']=='A-E06-01')['aceite_formal']='CONCLUIDO'
deve_falhar('R19 aceite formal não liberado', lambda: t.validar(d2, ENTREGAS, tecnico=reg2))
for ev in ('arquivo:nao/existe.json', 'arquivo:../', 'arquivo:gestao'):
    bad = copy.deepcopy(reg)
    next(x for x in bad['atividades'] if x['id']=='A-E05-02')['evidencias']=[ev]
    deve_falhar('R19 evidência inválida '+ev, lambda: t.validar_execucao_tecnica(ix2, bad))

if falhas:
    sys.exit('FALHOU · ' + '; '.join(falhas))
print('OK · regras do controle de atividades')
