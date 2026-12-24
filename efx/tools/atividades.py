"""Controle de atividades EFX. Somente biblioteca padrão.

Uso na raiz do projeto:
  python3 -B tools/atividades.py validar     estrutura, dependências e regras de conclusão
  python3 -B tools/atividades.py progresso   completude formal, parcial e funcional
  python3 -B tools/atividades.py pr          regras do PR (ambiente: PR_BODY, BASE_SHA)
  python3 -B tools/atividades.py matriz      camada × entrega (concluídas/total) e lista de atividades em Markdown
  python3 -B tools/atividades.py issues      JSONL para criar uma issue por atividade (não acessa a rede)
"""
import fnmatch
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ATIVIDADES = 'gestao/atividades.json'
CAMADAS = {'G', 'EXP', 'DOM', 'T1', 'T2', 'T3', 'T4', 'T5', 'T6'}
VERTICAIS = {'ATALHOS', 'PYTHON', 'CURSOS', 'TRANSVERSAL'}
ESTADOS = {'PENDENTE', 'EM_CURSO', 'BLOQUEADO', 'CONCLUIDO'}
EXECUTORES = {'HUMANO', 'IA', 'CI'}
CAMPOS_IA = {'estado', 'evidencia', 'pr'}
PROTEGIDOS_IA = {'gestao/registros/gates.json', 'gestao/registros/ensaios.json',
                 'gestao/registros/g2_casos.json', 'gestao/registros/riscos.json'}
PADRAO_ID = re.compile(r'A-E(\d{2})-(\d{2})')
EVIDENCIA = re.compile(r'(arquivo|pr|run|registro):\S+')


def exigir(ok, detalhe):
    if not ok:
        raise ValueError(detalhe)


def ler(caminho):
    return json.loads(Path(caminho).read_text(encoding='utf-8'))


def texto(x):
    return isinstance(x, str) and bool(x.strip())


def indexar(dados):
    indice = {a['id']: a for a in dados['atividades']}
    exigir(len(indice) == len(dados['atividades']), 'ID de atividade duplicado')
    return indice


def validar(dados, entregas, raiz=ROOT, tecnico=None):
    ent = {e['id']: e for e in entregas}
    exigir('pesos_entrega' not in dados, 'Pesos apenas em entregas.json')
    exigir(len(ent)==len(entregas) and all(type(e.get('peso_pct')) is int and e['peso_pct']>0 for e in entregas)
           and sum(e['peso_pct'] for e in entregas)==100, 'Pesos inválidos')
    ativ = indexar(dados)
    por_entrega = {k: [] for k in ent}
    for a in ativ.values():
        i = a['id']
        m = PADRAO_ID.fullmatch(i)
        exigir(m and f'E{m.group(1)}' == a['entrega'] and a['entrega'] in ent, f'ID ou entrega inválidos: {i}')
        por_entrega[a['entrega']].append(a)
        exigir(a['vertical'] in VERTICAIS and a['camadas'] and set(a['camadas']) <= CAMADAS, f'Camada ou vertical: {i}')
        exigir(a['executor'] in EXECUTORES and a['estado'] in ESTADOS, f'Executor ou estado: {i}')
        exigir(a.get('tipo_controle') in TIPOS_CONTROLE, f'Tipo de controle inválido: {i}')
        exigir(a['tipo_controle'] == 'EXECUCAO_TECNICA' if a['executor'] != 'HUMANO'
               else a['tipo_controle'] != 'EXECUCAO_TECNICA', f'Tipo incompatível com executor: {i}')
        exigir(texto(a['titulo']) and texto(a['criterio']), f'Título ou critério vazio: {i}')
        exigir(a['escopo'] and all(texto(e) and not e.startswith('/') and '..' not in e for e in a['escopo']),
               f'Escopo inválido: {i}')
        exigir(set(a.get('dependencias_tecnicas_aud_r17', [])) <= set(ativ) and i not in a.get('dependencias_tecnicas_aud_r17', []), f'Dependência técnica inválida: {i}')
        exigir(set(a['depende']) <= set(ativ) and i not in a['depende'], f'Dependência inválida: {i}')
    for a in ativ.values():  # sem ciclos
        visto, pilha = set(), list(set(a['depende']) | set(a.get('dependencias_tecnicas_aud_r17', [])))
        while pilha:
            x = pilha.pop()
            exigir(x != a['id'], f"Ciclo em {a['id']}")
            if x not in visto:
                visto.add(x)
                pilha += list(set(ativ[x]['depende']) | set(ativ[x].get('dependencias_tecnicas_aud_r17', [])))
    exigir(all(por_entrega.values()), 'Entrega sem atividade')
    if tecnico is not None:
        tecnico = validar_execucao_tecnica(ativ, tecnico, raiz)
    for a in ativ.values():
        i, e = a['id'], ent[a['entrega']]
        if a['estado'] in {'EM_CURSO', 'CONCLUIDO'} and not a.get('baseline'):
            # A preparação/execução técnica pode avançar sem aceite humano.
            # Conclusão formal e atividades de decisão mantêm todas as dependências.
            def satisfeita(x):
                return x['estado'] == 'CONCLUIDO' or (
                    a['estado'] == 'EM_CURSO' and not homologacao(a)
                    and (homologacao(x) or concluida_tecnicamente(x, tecnico)))
            deps = set(a['depende']) if a['estado'] == 'CONCLUIDO' else set(a.get('dependencias_tecnicas_aud_r17', a['depende']))
            if a['estado'] == 'CONCLUIDO':
                deps.update(a.get('dependencias_tecnicas_aud_r17', []))
            exigir(all(satisfeita(ativ[d]) for d in deps), f'Dependência aberta: {i}')
            if a['estado'] == 'CONCLUIDO' and not a.get('livre'):
                for d in e['depende']:
                    exigir(all(satisfeita(x) for x in por_entrega[d]),
                           f'Entrega {d} ainda aberta para {i}')
        if a['estado'] == 'CONCLUIDO':
            ev = a.get('evidencia') or []
            exigir(ev and all(EVIDENCIA.fullmatch(x) for x in ev), f'Conclusão sem evidência válida: {i}')
            for x in ev:
                if x.startswith('arquivo:'):
                    path = (raiz / x[8:]).resolve()
                    exigir(path.is_relative_to(raiz.resolve()) and path.is_file(), f'Arquivo de evidência ausente: {i} {x}')
            if a['executor'] == 'HUMANO' and not a.get('baseline'):
                exigir(texto(a.get('executado_por')) and texto(a.get('aprovado_por')) and
                       a['executado_por'].strip().casefold() != a['aprovado_por'].strip().casefold(),
                       f'Atividade humana exige executor e aprovador distintos: {i}')
    for k, e in ent.items():
        if e['estado'] == 'CONCLUIDO':
            ref = e.get('evidencia')
            exigir(texto(ref), f'Evidência ausente: {k}')
            arquivo, sep, ancora = ref.partition('#')
            path = (raiz / arquivo).resolve()
            exigir(path.is_relative_to(raiz.resolve()) and path.is_file(), f'Arquivo ausente: {k}')
            if sep:
                exigir(ancora == k.lower() and f'## {k}' in path.read_text(encoding='utf8').splitlines(),
                       f'Seção inválida: {k}')
            exigir(all(x['estado'] == 'CONCLUIDO' for x in por_entrega[k]), f'{k} concluída com atividade aberta')
    return ativ, por_entrega


# AUD-R14: homologação não bloqueia preparação técnica; aceite formal permanece intacto.
# Somente decisões/aceites, nunca ensaios reais ou correções, entram nesta classificação.
TIPOS_CONTROLE = {'HOMOLOGACAO', 'EXECUCAO_COM_EVIDENCIA_REAL', 'EXECUCAO_TECNICA'}

def homologacao(a):
    return a['tipo_controle'] == 'HOMOLOGACAO'


def concluida_tecnicamente(a, tecnico=None):
    return a['estado'] == 'CONCLUIDO' or (not homologacao(a) and tecnico is not None and tecnico[a['id']]['estado_tecnico'] in {'CONCLUIDO_TECNICAMENTE', 'CONCLUIDO_COM_EVIDENCIA_HISTORICA'})


def fila_tecnica(ativ, entregas, por_entrega, tecnico=None):
    """Triagem não autoriza publicação, execução sem insumo ou conclusão formal."""
    ent = {e['id']: e for e in entregas}
    fila = []
    for i, a in ativ.items():
        deps = set(a.get('dependencias_tecnicas_aud_r17', a['depende']))
        formais = set(a['depende']) | deps
        if not a.get('livre'):
            for d in ent[a['entrega']]['depende']:
                formais.update(x['id'] for x in por_entrega[d])
        abertas = sorted(d for d in deps if ativ[d]['estado'] != 'CONCLUIDO')
        aceites = sorted(d for d in formais if ativ[d]['estado'] != 'CONCLUIDO' and homologacao(ativ[d]))
        tecnicas = [d for d in abertas if not homologacao(ativ[d]) and not concluida_tecnicamente(ativ[d], tecnico)]
        fila.append({'id': i, 'estado_formal': a['estado'],
                     'preparacao_tecnica_permitida': a['estado'] != 'CONCLUIDO',
                     'execucao_integral_sem_dependencias_tecnicas': not tecnicas and not homologacao(a),
                     'dependencias_tecnicas': tecnicas,
                     'dependencias_formais': sorted(d for d in formais if ativ[d]['estado'] != 'CONCLUIDO'),
                     'homologacao_pendente': aceites,
                     'aceite_proprio_pendente': homologacao(a) and a['estado'] != 'CONCLUIDO'})
    return fila


def consolidar_entregas(ativ, entregas, por_entrega, tecnico=None):
    fila = {x['id']: x for x in fila_tecnica(ativ, entregas, por_entrega, tecnico)}
    resultado = []
    for e in entregas:
        grupo = por_entrega[e['id']]
        tecnicas = [a for a in grupo if not homologacao(a)]
        abertas = [a for a in tecnicas if not concluida_tecnicamente(a, tecnico)]
        resultado.append({'id': e['id'], 'estado_formal': e['estado'],
                          'tecnicas_total': len(tecnicas),
                          'tecnicas_concluidas_formalmente': sum(a['estado'] == 'CONCLUIDO' for a in tecnicas),
                          'tecnicas_concluidas': len(tecnicas) - len(abertas),
                          'tecnicas_abertas': [a['id'] for a in abertas],
                          'homologacoes_abertas': [a['id'] for a in grupo if homologacao(a) and a['estado'] != 'CONCLUIDO'],
                          'preparacao_disponivel': [a['id'] for a in abertas if fila[a['id']]['preparacao_tecnica_permitida']],
                          'sem_dependencias_tecnicas_abertas': [a['id'] for a in abertas if fila[a['id']]['execucao_integral_sem_dependencias_tecnicas']]})
    return resultado


def progresso(dados, entregas, ativ=None, por_entrega=None, tecnico=None):
    ent = {e['id']: e for e in entregas}
    pesos = {k:e['peso_pct'] for k,e in ent.items()}
    formal = sum(pesos[k] for k, e in ent.items() if e['estado'] == 'CONCLUIDO')
    parcial = sum(pesos[k] * sum(x['estado'] == 'CONCLUIDO' for x in v) / len(v) for k, v in por_entrega.items())
    return {
        'formal_por_quantidade': round(100 * sum(e['estado'] == 'CONCLUIDO' for e in ent.values()) / len(ent), 2),
        'formal_ponderada': formal,
        'fila_tecnica': fila_tecnica(ativ, entregas, por_entrega, tecnico),
        'entregas_reconciliadas': consolidar_entregas(ativ, entregas, por_entrega, tecnico),
        'parcial_ponderada': round(parcial, 2),
        'atividades': {s: sum(a['estado'] == s for a in ativ.values()) for s in sorted(ESTADOS)},
        'por_camada': {c: [sum(1 for a in ativ.values() if c in a['camadas'] and a['estado'] == 'CONCLUIDO'),
                           sum(1 for a in ativ.values() if c in a['camadas'])] for c in sorted(CAMADAS)},
        'por_vertical': {v: [sum(1 for a in ativ.values() if a['vertical'] == v and a['estado'] == 'CONCLUIDO'),
                             sum(1 for a in ativ.values() if a['vertical'] == v)] for v in sorted(VERTICAIS)},
    }


def validar_execucao_tecnica(ativ, registro, raiz=ROOT):
    linhas = registro['atividades']
    ix = {x['id']: x for x in linhas}
    exigir(len(ix) == len(linhas) and set(ix) == set(ativ), 'Register técnico divergente')
    estados = {'CONCLUIDO_COM_EVIDENCIA_HISTORICA', 'CONCLUIDO_TECNICAMENTE',
               'PENDENTE_VERIFICACAO', 'EM_EXECUCAO', 'RESTRICAO_COMPROVADA', 'NAO_APLICAVEL'}
    for i, x in ix.items():
        exigir(x['estado_tecnico'] in estados, f'Estado técnico inválido: {i}')
        exigir(x['aceite_formal'] == ativ[i]['estado'], f'Aceite divergente: {i}')
        if x['estado_tecnico'].startswith('CONCLUIDO'):
            exigir(x['evidencias'] and all(EVIDENCIA.fullmatch(e) for e in x['evidencias']),
                   f'Conclusão técnica sem evidência: {i}')
            for ev in x['evidencias']:
                if ev.startswith('arquivo:'):
                    path = (raiz / ev[8:]).resolve()
                    exigir(path.is_relative_to(raiz.resolve()) and path.is_file(), f'Evidência técnica ausente: {i} {ev}')
        if x['estado_tecnico'] == 'CONCLUIDO_COM_EVIDENCIA_HISTORICA':
            exigir(ativ[i]['estado'] == 'CONCLUIDO' and x['evidencias'] == ativ[i]['evidencia'],
                   f'Histórico divergente: {i}')
        if x['estado_tecnico'] == 'NAO_APLICAVEL':
            exigir(homologacao(ativ[i]), f'Execução técnica omitida: {i}')
        if x['estado_tecnico'] == 'RESTRICAO_COMPROVADA':
            exigir(bool(x['restricoes']), f'Restrição sem registro: {i}')
        for restricao in x['restricoes']:
            exigir(all(texto(restricao.get(k)) for k in
                       ('operacao', 'pre_requisito', 'evidencia', 'alternativa', 'resolucao')),
                   f'Restrição incompleta: {i}')
    return ix


def progresso_tecnico(ativ, entregas, por_entrega, tecnico):
    """Separate technical completion from formal acceptance; no inferred test pass."""
    concluidos = {'CONCLUIDO_COM_EVIDENCIA_HISTORICA', 'CONCLUIDO_TECNICAMENTE'}
    linhas = []
    for e in entregas:
        grupo = [a for a in por_entrega[e['id']] if not homologacao(a)]
        feitos = [a for a in grupo if tecnico[a['id']]['estado_tecnico'] in concluidos]
        linhas.append({'id': e['id'], 'peso_pct': e['peso_pct'],
                       'total_tecnico': len(grupo), 'concluido_tecnico': len(feitos),
                       'concluidos_sem_aceite': [a['id'] for a in feitos if a['estado'] != 'CONCLUIDO']})
    total = sum(x['total_tecnico'] for x in linhas)
    feitos = sum(x['concluido_tecnico'] for x in linhas)
    peso = sum(x['peso_pct'] for x in linhas if x['total_tecnico'])
    return {'total': total, 'concluidos': feitos,
            'percentual_quantidade': round(100 * feitos / total, 2) if total else None,
            'percentual_ponderado': round(100 * sum(x['peso_pct'] * x['concluido_tecnico'] / x['total_tecnico'] for x in linhas if x['total_tecnico']) / peso, 2) if peso else None,
            'peso_aplicavel': peso, 'entregas': linhas}


def cobertura_evidencias_ci(ativ, entregas, por_entrega, tecnico):
    """Run references are traceability, not independently verified PASS results."""
    def resumo(grupo):
        aplicaveis = [a for a in grupo if not homologacao(a)]
        refs = [a for a in aplicaveis if any(e.startswith('run:') for e in tecnico[a['id']]['evidencias'])]
        return {'atividades_tecnicas': len(aplicaveis), 'com_referencia_run': len(refs),
                'sem_referencia_run': len(aplicaveis)-len(refs),
                'percentual_rastreabilidade': round(100*len(refs)/len(aplicaveis),2) if aplicaveis else None,
                'ids_com_run': [a['id'] for a in refs]}
    return {'global': resumo(ativ.values()),
            'por_entrega': {e['id']: resumo(por_entrega[e['id']]) for e in entregas},
            'por_camada': {c: resumo([a for a in ativ.values() if c in a['camadas']]) for c in sorted(CAMADAS)},
            'por_vertical': {v: resumo([a for a in ativ.values() if a['vertical']==v]) for v in sorted(VERTICAIS)},
            'criterio': 'Referência run não implica PASS, vigência ou cobertura integral; ausência não implica teste não executado.'}


def cobertura_governanca(ativ, tecnico, autorizacao):
    """Measure explicit links, not inferred coverage or permission to modify."""
    escopos = autorizacao['activities']
    linhas = []
    for i, a in sorted(ativ.items()):
        refs = tecnico[i]['evidencias']
        linhas.append({'id': i, 'entrega': a['entrega'],
                       'escopo_kernel_individual': i in escopos,
                       'pr_explicito': bool(a.get('pr')),
                       'referencias_ci': [e for e in refs if e.startswith('run:')],
                       'referencias_pr': [e for e in refs if e.startswith('pr:')],
                       'estado_formal': a['estado'],
                       'estado_tecnico': tecnico[i]['estado_tecnico']})
    return {'total': len(linhas),
            'escopo_kernel_individual': sum(x['escopo_kernel_individual'] for x in linhas),
            'pr_explicito': sum(x['pr_explicito'] for x in linhas),
            'com_referencia_ci': sum(bool(x['referencias_ci']) for x in linhas),
            'atividades': linhas}


def funcional(raiz=ROOT):
    g2 = ler(raiz / 'gestao/registros/g2_casos.json')
    ens = ler(raiz / 'gestao/registros/ensaios.json')
    gates = ler(raiz / 'gestao/registros/gates.json')
    exec_g2 = sum(x['Status funcional'] != 'PENDENTE' for x in g2)
    return {'ensaios_executados': exec_g2 + len(ens), 'ensaios_planejados': len(g2) + sum(len(ler(raiz / f'gestao/registros/g{n}_casos.json')) for n in (3,4)),
            'gates_aprovados': sum(g['Status'] == 'APROVADO' for g in gates), 'gates_total': len(gates)}


def verificar_pr(head, base, corpo, arquivos, entregas_head=None, entregas_base=None):
    """Regras do PR. head/base: dados de atividades. Sem base, o PR introduz o controle: vale só a validação."""
    ia = bool(re.search(r'\[x\]\s*produzido\s+(totalmente|parcialmente)\s+com\s+ia', corpo or '', re.I))
    if ia:
        def pesos(rows):
            return {e['id']:e['peso_pct'] for e in rows or []}
        exigir(pesos(entregas_head)==pesos(entregas_base), 'PR com IA não altera peso_pct')
    if base is None:
        inicial = {ATIVIDADES, 'tools/atividades.py', 'tests/atividades.py', 'AGENTS.md',
                   'CLAUDE.md', 'README.md', 'docs/controle-atividades.md',
                   '.github/workflows/atividades.yml', '.github/CODEOWNERS',
                   '.github/ISSUE_TEMPLATE/atividade.yml', '.github/pull_request_template.md'}
        exigir(ATIVIDADES in arquivos and set(arquivos) <= inicial, 'Escopo inicial inválido')
        return set(), ia
    ativ = indexar(head)
    citadas = set()
    for linha in re.findall(r'^\s*Atividades?:\s*(.+)$', corpo or '', re.M | re.I):
        citadas |= set(re.findall(r'A-E\d{2}-\d{2}', linha))
    exigir(citadas, 'O corpo do PR deve citar a atividade: linha "Atividade: A-E04-01"')
    exigir(len(citadas)==1, 'Uma atividade por PR')
    exigir(citadas <= set(ativ), f'Atividade inexistente: {sorted(citadas - set(ativ))}')
    for i in citadas:
        exigir(ativ[i]['estado'] in {'EM_CURSO', 'CONCLUIDO'}, f'{i} deve estar EM_CURSO ou CONCLUIDO no PR')
    permitido = [ATIVIDADES] + [p for i in citadas for p in ativ[i]['escopo']]
    fora = [f for f in arquivos if not any(fnmatch.fnmatchcase(f, p) for p in permitido)]
    exigir(not fora, f'Arquivos fora do escopo das atividades citadas: {fora}')
    antes = indexar(base)
    exigir(set(antes) <= set(ativ), 'Remoção de atividade exige migração revisada')
    exigir(all(not a.get('baseline') or antes.get(i,{}).get('baseline')
               for i,a in ativ.items()), 'Baseline restrita à instalação')
    if ia:
        exigir(set(antes)==set(ativ), 'IA não cria atividades')
        exigir('gestao/entregas.json' not in arquivos, 'IA não altera o plano formal')
    alteradas = {i for i, a in ativ.items() if antes.get(i) != a}
    exigir(alteradas <= citadas, f'Atividades alteradas e não citadas: {sorted(alteradas - citadas)}')
    if ia:
        exigir(not (set(arquivos) & PROTEGIDOS_IA), f'PR com IA não altera resultados: {sorted(set(arquivos) & PROTEGIDOS_IA)}')
        for i in alteradas:
            if i in antes:
                mudou = {k for k in set(ativ[i]) | set(antes[i]) if ativ[i].get(k) != antes[i].get(k)}
                exigir(mudou <= CAMPOS_IA, f'PR com IA não altera {sorted(mudou - CAMPOS_IA)} de {i}')
            if ativ[i]['estado'] == 'CONCLUIDO' and (i not in antes or antes[i]['estado'] != 'CONCLUIDO'):
                exigir(ativ[i]['executor'] != 'HUMANO', f'PR com IA não conclui atividade humana: {i}')
    return citadas, ia


def git(*args):
    return subprocess.run(['git', *args], cwd=ROOT, check=True, capture_output=True, text=True).stdout


def principal(cmd):
    dados, entregas = ler(ROOT / ATIVIDADES), ler(ROOT / 'gestao/entregas.json')
    registro = ler(ROOT / 'gestao/registros/execucao_tecnica.json')
    ativ, por = validar(dados, entregas, tecnico=registro)
    tecnico = validar_execucao_tecnica(ativ, registro)
    if cmd == 'validar':
        print(f'OK · {len(ativ)} atividades em {len(por)} entregas')
    elif cmd == 'progresso':
        print(json.dumps({**progresso(dados, entregas, ativ, por, tecnico), 'funcional': funcional(), 'cobertura_governanca': cobertura_governanca(ativ, tecnico, ler(ROOT / 'gestao/normalizacao/register/authorization.v0.1.0.json')), 'rastreabilidade_ci': cobertura_evidencias_ci(ativ, entregas, por, tecnico), 'progresso_tecnico': progresso_tecnico(ativ, entregas, por, tecnico), 'execucao_tecnica': {s: sum(x['estado_tecnico'] == s for x in tecnico.values()) for s in sorted({x['estado_tecnico'] for x in tecnico.values()})}}, ensure_ascii=False, indent=2))
    elif cmd == 'matriz':
        ids = sorted(por)
        print('| Camada | ' + ' | '.join(ids) + ' |\n|---|' + '---|' * len(ids))
        for c in sorted(CAMADAS, key=lambda x: (x[0] == 'T', x)):
            cel = []
            for e in ids:
                xs = [a for a in por[e] if c in a['camadas']]
                cel.append(f"{sum(a['estado'] == 'CONCLUIDO' for a in xs)}/{len(xs)}" if xs else '·')
            print(f"| {c} · {dados['camadas'][c]} | " + ' | '.join(cel) + ' |')
        print('\n| ID | Vertical | Camadas | Executor | Estado | Critério |\n|---|---|---|---|---|---|')
        for a in ativ.values():
            print(f"| {a['id']} | {a['vertical']} | {', '.join(a['camadas'])} | {a['executor']} | {a['estado']} | {a['criterio']} |")
    elif cmd == 'issues':
        for a in ativ.values():
            corpo = (f"**Entrega:** {a['entrega']} · **Vertical:** {a['vertical']} · **Camadas:** {', '.join(a['camadas'])}\n"
                     f"**Executor:** {a['executor']}\n\n**Critério:** {a['criterio']}\n\n**Escopo de arquivos:** "
                     f"{', '.join(a['escopo'])}\n**Depende de:** {', '.join(a['depende']) or '—'}")
            print(json.dumps({'title': f"{a['id']} · {a['titulo']}", 'body': corpo,
                              'labels': [a['entrega'], a['vertical'], a['executor'], *a['camadas']]}, ensure_ascii=False))
    elif cmd == 'pr':
        base_sha = os.environ['BASE_SHA']
        exigir(re.fullmatch('[a-f0-9]{40}',base_sha), 'SHA inválido')
        base = None
        if git('ls-tree','--name-only',base_sha,'--',ATIVIDADES).strip():
            base = json.loads(git('show', f'{base_sha}:{ATIVIDADES}'))
            exigir(isinstance(base,dict), 'Base inválida')
        arquivos = git('diff','--no-renames','--name-only','-z',f'{base_sha}...HEAD').split('\0')[:-1]
        plano_base = json.loads(git('show', f'{base_sha}:gestao/entregas.json'))
        citadas, ia = verificar_pr(dados, base, os.environ.get('PR_BODY', ''), arquivos, entregas, plano_base)
        print('OK · atividades', ', '.join(sorted(citadas)), '· IA' if ia else '· sem marca de IA')
    else:
        raise ValueError('Comando desconhecido')


if __name__ == '__main__':
    try:
        principal(sys.argv[1])
    except (ValueError, KeyError, IndexError, OSError, subprocess.CalledProcessError) as e:
        sys.exit('BLOQUEADO · ' + (str(e) if isinstance(e, ValueError) else f'{type(e).__name__}: {e}'))
