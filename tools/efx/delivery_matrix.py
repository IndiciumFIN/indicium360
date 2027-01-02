"""One detailed delivery sheet per EXEC, derived from the registers, the tree and git.

It approves no criterion, issues no certificate without the official closure
rule and writes nothing to the Ledger. The register holds only facts that can
be rebuilt from the files in the tree, so a shallow checkout can verify it.
Commit history and open branches only enrich the pull request bodies.
"""
import argparse
import csv
import json
import re
import subprocess
import unicodedata
from pathlib import Path

from tools.efx.counter import resolve_plan
from tools.efx.official_linkage import _population
from validators.validate_registers import validate_evidence_reference

LEDGER = 'registers/execution/r.e.execution-ledger.register.json'
LINKAGE = 'registers/execution/r.e.activity-linkage.register.json'
REGISTER = 'registers/execution/r.e.delivery-matrix.register.json'
MASTER = 'planning/p.m.master-plan.plan.json'
HANDOFF = 'docs/handoff/efx-handoff-integral-v1.0.0.md'
WORKFLOWS = '.github/workflows'
CRITERIA = tuple('CHK-%02d' % i for i in range(1, 14))
REQUIRED = {
    'CHK-01': 'delimitação do escopo confirmada por responsável',
    'CHK-02': 'matriz de atividades e subatividades reconciliadas',
    'CHK-03': 'lista de entregáveis com caminho, versão e SHA',
    'CHK-04': 'dependências satisfeitas, com evidência de cada uma',
    'CHK-05': 'avaliação de reuso: reutilizar, atualizar ou criar, por artefato',
    'CHK-06': 'resultado dos validadores de contrato sobre este escopo',
    'CHK-07': 'evidência funcional da implementação no SHA auditado',
    'CHK-08': 'testes positivos e negativos do escopo, com resultado',
    'CHK-09': 'run, job e SHA de uma CI concluída com sucesso',
    'CHK-10': 'ressalvas e exceções registradas',
    'CHK-11': 'Master, Ledger e Counter reconciliados',
    'CHK-12': 'parecer de revisão e homologação por pessoa autorizada',
    'CHK-13': 'critério específico da EXEC com teste de aceite próprio',
}
ACTIVITY_CRITERION_TERMS = {
    'CHK-01': ('scope', 'escopo', 'architecture', 'arquitetura', 'applicability',
               'aplicabilidade', 'impact', 'impacto', 'roadmap'),
    'CHK-02': ('activity', 'activities', 'atividade', 'atividades', 'subactivity',
               'subatividade', 'requirement', 'requisito', 'mapping', 'mapeamento',
               'execution', 'execs', 'planejamento', 'planning'),
    'CHK-03': ('artifact', 'artefato', 'deliverable', 'entregavel', 'inventory',
               'inventario', 'path', 'caminho', 'version', 'versao', 'identity',
               'identidade', 'directory', 'diretorio', 'type', 'tipo', 'metamodel',
               'metamodelo', 'dictionary', 'dicionario', 'source', 'fonte', 'branch',
               'branches', 'zip', 'package', 'pacote', 'evidence', 'evidencia'),
    'CHK-04': ('dependency', 'dependencies', 'dependencia', 'dependencias',
               'propagation', 'propagacao', 'upstream', 'downstream'),
    'CHK-05': ('reuse', 'reuso', 'duplicate', 'duplicidade', 'duplicidades',
               'redundancy', 'redundancia', 'existing', 'existentes'),
    'CHK-06': ('contract', 'contrato', 'validator', 'validador', 'normative',
               'normativo', 'norma', 'pilot', 'piloto', 'license', 'licenca',
               'schema', 'compliance', 'conformidade', 'provider', 'provedor',
               'metamodelo'),
    'CHK-07': ('implement', 'implementation', 'implementacao', 'code', 'codigo',
               'generator', 'gerador', 'updater', 'atualizador', 'adapter',
               'adaptador', 'build', 'construir'),
    'CHK-08': ('test', 'teste', 'tests', 'testes', 'regression', 'regressao',
               'verify', 'verificar', 'verification', 'verificacao', 'audit',
               'auditoria'),
    'CHK-09': ('ci', 'job', 'workflow', 'automacao', 'automation', 'run', 'check',
               'checks', 'gate', 'pipeline', 'deploy', 'publicacao'),
    'CHK-10': ('exception', 'excecao', 'limitation', 'limitacao', 'hold', 'rollback',
               'reversao', 'restore', 'restauracao', 'security', 'seguranca', 'loss',
               'perda', 'finding', 'achado', 'pending', 'pendencia', 'bloqueio'),
    'CHK-11': ('register', 'registro', 'reconcile', 'reconciliacao', 'delta', 'update',
               'atualizacao', 'sync', 'canonical', 'canonic', 'counter', 'contador',
               'rename', 'renomeacao'),
    'CHK-12': ('review', 'revisao', 'homologation', 'homologacao', 'approval',
               'aprovacao', 'owner', 'responsavel', 'certification', 'certificacao'),
}
ACTIVITY_CRITERION_FALLBACK = {
    'FRONT': 'CHK-02',
    'MAPPING_REVIEW': 'CHK-02',
    'HANDOFF_PENDING': 'CHK-10',
    'GLOBAL_GATE': 'CHK-09',
    'PLAN_PENDING': 'CHK-02',
    'SUBACTIVITY': 'CHK-02',
}
ACTIVITY_CRITERION_STOPWORDS = frozenset(
    'a as o os de da do das dos e em no na nos nas um uma para por com sem ao aos '
    'the and or of to from by with for in on an is are'.split()
)
OWNERSHIP = 'registers/execution/r.e.file-ownership.register.json'
DEPENDENCIES = 'registers/execution/r.e.requirement-dependencies.register.json'
PROPOSALS = 'audit/au.subatividades-detalhamento-proposto.report.csv'
STEP = re.compile(r'^\s*(?:-\s+)?id:\s*(JOB_\d+_exec_(\d{6})_act_\d+)\s*$', re.MULTILINE)
CODE = re.compile(r'\.(py|rb|js|ps1|sh)$')
TEST = re.compile(r'(^|/)test[_-][^/]*\.(py|ps1|js)$')


def _git(root, *args):
    return subprocess.check_output(['git', '-C', str(root), *args], stderr=subprocess.DEVNULL)


def _json(root, path):
    return json.loads((Path(root) / path).read_text(encoding='utf-8'))


def _tracked(root):
    raw = _git(root, 'ls-files', '-z').decode('utf-8', 'surrogateescape')
    return sorted(filter(None, raw.split('\0')))


def _mentions(number):
    return re.compile(r'(?:EXEC[-_]?0*%d|exec_0*%d)(?!\d)' % (number, number), re.IGNORECASE)


def _automation(root, tracked):
    """Workflow steps and code files that name each EXEC in the current tree."""
    steps, texts = {}, {}
    for path in tracked:
        if path.startswith(WORKFLOWS) or CODE.search(path):
            texts[path] = (Path(root) / path).read_text(encoding='utf-8', errors='replace')
        if path.startswith(WORKFLOWS):
            for step, number in STEP.findall(texts[path]):
                steps.setdefault('EXEC-' + number, []).append({'workflow': path, 'step': step})
    return steps, texts


def _closed(criterion, root):
    evidence = criterion.get('evidence') or []
    if criterion.get('status') == 'APROVADO':
        return bool(evidence) and all(validate_evidence_reference(item, root) for item in evidence)
    return criterion.get('status') == 'NAO_APLICAVEL' and bool(str(criterion.get('justification') or '').strip())


def _listed(text, heading, prefix):
    """Items written as "ID text; ID text." under one handoff heading."""
    section = text.split('## ' + heading + '\n', 1)[1].split('\n## ', 1)[0]
    found = re.findall(r'\b(%s\d{2})\s+(.*?)(?=;\s*%s\d{2}\b|\.\s|\.?$)' % (prefix, prefix), section, re.MULTILINE)
    return [(i, t.strip()) for i, t in found]


def open_activities(root, owners):
    """Work outside the EXEC identities that has no recorded closure."""
    master = _json(root, MASTER)
    handoff = (Path(root) / HANDOFF).read_text(encoding='utf-8')
    rows = []

    def add(kind, identifier, text, state, source):
        rows.append({'kind': kind, 'id': identifier, 'text': text, 'recorded_state': state,
                     'owner': owners.get(identifier), 'source': source})

    for row in master.get('activities') or []:
        if row.get('status') not in ('CONCLUIDO', 'MERGED'):
            add('FRONT', row['id'], row.get('subject'), row.get('status'), MASTER)
            rows[-1]['owner'] = rows[-1]['owner'] or row.get('owner')
    for row in (master.get('mapping_review') or {}).get('items', []):
        add('MAPPING_REVIEW', row['source_ref'], row.get('subject'), row.get('status'), MASTER)
    for number, text in enumerate(master.get('pending') or [], 1):
        add('PLAN_PENDING', 'PLAN-%02d' % number, text, 'PENDING', MASTER)
    for identifier, text in _listed(handoff, 'Pendências técnicas', 'PT'):
        add('HANDOFF_PENDING', identifier, text, 'NO_RECORDED_CLOSURE', HANDOFF)
    for identifier, text in _listed(handoff, 'Gates globais', 'G'):
        add('GLOBAL_GATE', identifier, text, 'NO_RECORDED_CLOSURE', HANDOFF)
    for row in master.get('pilots') or []:
        if not row.get('contract_ref'):
            add('PILOT_WITHOUT_CONTRACT', row['id'], row.get('type'), row.get('status'), MASTER)
    return rows


def _proposals(root):
    """Detail proposed for subactivities. A blank decision means it is not approved."""
    with open(Path(root) / PROPOSALS, encoding='utf-8-sig', newline='') as handle:
        return {row['subatividade']: {
            'delivery': row['entrega_proposta'], 'passes_when': row['aceite_passa_quando'],
            'fails_when': row['aceite_falha_quando'], 'depends_on': row['depende_de'],
            'open_question': row['bloqueio_ou_decisao'], 'decision': row['decisao'] or None,
        } for row in csv.DictReader(handle, delimiter=';')}


def _normalize_activity_text(text):
    normalized = unicodedata.normalize('NFKD', str(text or '').casefold())
    normalized = ''.join(char for char in normalized if not unicodedata.combining(char))
    return ' '.join(re.findall(r'[a-z0-9]+', normalized))


def _activity_criterion_matches(kind, text, exception_description=None):
    normalized = _normalize_activity_text(text)
    words = set(normalized.split())
    matches = {}
    for criterion, terms in ACTIVITY_CRITERION_TERMS.items():
        hits = sorted(term for term in terms
                      if ' ' + _normalize_activity_text(term) + ' ' in ' ' + normalized + ' ')
        if hits:
            matches[criterion] = hits
    if kind == 'PILOT_WITHOUT_CONTRACT':
        matches.setdefault('CHK-06', ['contract relationship missing'])
    if exception_description:
        exception_words = set(_normalize_activity_text(exception_description).split())
        exception_words -= ACTIVITY_CRITERION_STOPWORDS
        activity_words = words - ACTIVITY_CRITERION_STOPWORDS
        if len(activity_words) >= 4 and activity_words.issubset(exception_words):
            matches['CHK-13'] = sorted(activity_words)
    if matches:
        return matches, 'TEXT_RULE'
    return {ACTIVITY_CRITERION_FALLBACK.get(kind, 'CHK-02'): []}, 'CATEGORY_FALLBACK'


def _activity_chk_linkage(kind, text, activity_status, owner, criteria_by_execution):
    owner_criteria = criteria_by_execution.get(owner) or {}
    exception = owner_criteria.get('CHK-13') or {}
    matches, basis = _activity_criterion_matches(
        kind, text, exception.get('description'))
    status = 'PROPOSED_REVIEW' if owner_criteria else 'HOLD_NO_OWNER'
    links = []
    for criterion in sorted(matches):
        source = owner_criteria.get(criterion) or {}
        hits = matches[criterion]
        reason = ('Correspondência lexical com: ' + ', '.join(hits) + '.'
                  if hits else 'Regra de contingência pela categoria; requer confirmação humana.')
        links.append({
            'id': criterion,
            'classification': 'EXCEPTION' if criterion == 'CHK-13' else 'STANDARD',
            'mapping_status': status,
            'owner_criterion_status': source.get('status'),
            'reason': reason,
            'official': False,
            'certified': False,
            'formal_closure': False,
        })
    return {
        'status': status,
        'basis': basis,
        'activity_status': activity_status,
        'owner_execution': owner if owner_criteria else None,
        'criteria': links,
        'official': False,
        'certified': False,
        'formal_closure': False,
    }


def _subactivities(record, proposals, owner, criteria_by_execution):
    """Subactivities and the tasks still open under them, in Ledger order."""
    rows = []
    for item in record.get('subactivities') or []:
        for parent, node in [(None, item)] + [(item['id'], t) for t in item.get('remaining_activities') or []]:
            text = node.get('activity')
            rows.append({
                'id': node['id'], 'parent': parent, 'status': node.get('status'),
                'activity': text, 'proposal': proposals.get(node['id']),
                'chk_linkage': _activity_chk_linkage(
                    'SUBACTIVITY', text, node.get('status'), owner, criteria_by_execution),
            })
    return rows


def build(root):
    root = Path(root)
    ledger = _json(root, LEDGER)
    population = _population(ledger)
    plan = [r['id'] for r in resolve_plan(ledger)['items']]
    bindings, owners = {}, {}
    for row in _json(root, LINKAGE)['bindings']:
        if row.get('owner'):
            owners[row['id']] = row['owner']
            bindings.setdefault(row['owner'], {}).setdefault(row['kind'], []).append(row['id'])
    steps, texts = _automation(root, _tracked(root))
    proposals = _proposals(root)
    owned = {}
    for item in _json(root, OWNERSHIP)['files']:
        if item.get('owner'):
            owned.setdefault(item['owner'], []).append(item['path'])
    declared = {r['id']: r['depends_on'] for r in _json(root, DEPENDENCIES)['requirements']}
    rows = []
    criteria_by_execution = {}
    for eid in sorted(i for i in population if re.fullmatch(r'EXEC-\d{6}', i)):
        record = population[eid]
        pattern = _mentions(int(eid[-6:]))
        named = sorted(p for p, t in texts.items() if not p.startswith(WORKFLOWS) and pattern.search(t))
        tests = [p for p in named if TEST.search(p)]
        recorded = {c['id']: c for c in (record.get('formal_closure_check') or {}).get('criteria') or []}
        criteria = [{'id': c, 'description': recorded.get(c, {}).get('description'),
                     'status': recorded.get(c, {}).get('status', 'ABSENT'),
                     'evidence': recorded.get(c, {}).get('evidence') or [],
                     'closed': c in recorded and _closed(recorded[c], root)} for c in CRITERIA]
        criteria_by_execution[eid] = {criterion['id']: criterion for criterion in criteria}
        dependencies = record.get('dependencies') or []
        gaps = []
        if not named:
            gaps.append('NO_CODE_NAMES_EXEC')
        if not tests:
            gaps.append('NO_TEST_NAMES_EXEC')
        if eid not in steps:
            gaps.append('NO_CI_STEP')
        if any(d not in population for d in dependencies):
            gaps.append('UNKNOWN_DEPENDENCY')
        if any(c['status'] == 'ABSENT' for c in criteria):
            gaps.append('CRITERIA_INCOMPLETE')
        if eid not in bindings:
            gaps.append('NO_LINKED_ITEMS')
        if not all(c['closed'] for c in criteria):
            gaps.append('CRITERIA_OPEN')
        rows.append({
            'id': eid, 'in_active_plan': eid in plan,
            'activity': record.get('activity') or record.get('title') or record.get('scope'),
            'status': record.get('status'), 'priority': record.get('priority'),
            'subactivities': _subactivities(record, proposals, eid, criteria_by_execution),
            'owned_artifacts': sorted(owned.get(eid, [])),
            'requirements': [{'id': i, 'depends_on': declared[i]}
                             for i in sorted(declared) if owners.get(i) == eid],
            'dependencies': dependencies, 'reuse': record.get('reuse_execution_refs') or [],
            'linked_items': {k: sorted(v) for k, v in sorted(bindings.get(eid, {}).items())},
            'ci_steps': steps.get(eid, []), 'code': named, 'tests': tests,
            'criteria': criteria, 'gaps': gaps,
            'certificate': 'HOLD' if 'CRITERIA_OPEN' in gaps else 'ELIGIBLE_FOR_REVIEW',
        })
    other_open = open_activities(root, owners)
    for item in other_open:
        item['chk_linkage'] = _activity_chk_linkage(
            item['kind'], item['text'], item['recorded_state'], item['owner'],
            criteria_by_execution)
    linked_rows = other_open + [
        subactivity for execution in rows for subactivity in execution['subactivities']
    ]
    exception_executions = {
        execution['id'] for execution in rows
        if any(criterion['id'] == 'CHK-13' for criterion in execution['criteria'])
    }
    linked_exceptions = {
        item['chk_linkage']['owner_execution']
        for item in linked_rows
        if any(criterion['id'] == 'CHK-13' for criterion in item['chk_linkage']['criteria'])
    }
    return {'version': '0.2.0', 'status': 'DERIVED_HOLD_REVIEW', 'active_plan': plan,
            'sources': [LEDGER, LINKAGE, MASTER, HANDOFF, WORKFLOWS, OWNERSHIP, DEPENDENCIES, PROPOSALS],
            'canonical_write': False,
            'unassigned_requirements': sorted(i for i in declared if not owners.get(i)),
            'activity_criterion_linkage': {
                'activities': len(linked_rows),
                'with_candidate_criteria': sum(bool(item['chk_linkage']['criteria'])
                                               for item in linked_rows),
                'proposed_review': sum(item['chk_linkage']['status'] == 'PROPOSED_REVIEW'
                                       for item in linked_rows),
                'hold_no_owner': sum(item['chk_linkage']['status'] == 'HOLD_NO_OWNER'
                                     for item in linked_rows),
                'official_links': 0,
                'certified': False,
                'formal_closure': False,
            },
            'exception_criteria': {
                'instances': len(exception_executions),
                'linked_to_activity': len(exception_executions & linked_exceptions),
                'unlinked': len(exception_executions - linked_exceptions),
                'unlinked_executions': sorted(exception_executions - linked_exceptions),
                'status': 'HOLD_MAPPING' if exception_executions - linked_exceptions else 'PROPOSED_REVIEW',
            },
            'executions': rows, 'other_open_activities': other_open}


def history(root, eid):
    """Files changed by commits that name the EXEC. None means history is not available."""
    if _git(root, 'rev-parse', '--is-shallow-repository').decode().strip() == 'true':
        return None
    number = int(eid[-6:])
    raw = _git(root, 'log', '--no-merges', '-i', '-E', '--grep=EXEC[-_]?0*%d([^0-9]|$)' % number,
               '--name-only', '--format=%x00%h %s').decode('utf-8', 'replace')
    files, commits = {}, []
    for block in filter(None, raw.split('\0')):
        lines = [x for x in block.split('\n') if x]
        commits.append(lines[0])
        for path in lines[1:]:
            files.setdefault(path, lines[0].split()[0])
    present = set(_tracked(root))
    return {'commits': commits,
            'present': {p: c for p, c in sorted(files.items()) if p in present},
            'absent': sorted(p for p in files if p not in present)}


def candidates(root, refs):
    """Paths each open branch changes against HEAD. A candidate is not a delivery."""
    changed = {}
    for label, ref in refs:
        raw = _git(root, 'diff', '--name-only', '-z', 'HEAD...' + ref).decode('utf-8', 'surrogateescape')
        for path in filter(None, raw.split('\0')):
            changed.setdefault(path, []).append(label)
    return changed


def _table(head, rows):
    out = ['| ' + ' | '.join(head) + ' |', '|' + '---|' * len(head)]
    return out + ['| ' + ' | '.join(str(v).replace('|', '/').replace('\n', ' ') for v in row) + ' |' for row in rows]


def body(row, head, past=None, open_changes=None):
    """Markdown for the pull request of one EXEC."""
    open_changes = open_changes or {}
    closed = sum(c['closed'] for c in row['criteria'])
    out = ['# %s: %s' % (row['id'], row['activity'] or 'atividade não descrita no Ledger'), '',
           '**Certificado:** %s, não emitido. **Critérios fechados:** %d de %d.' % (row['certificate'], closed, len(row['criteria'])),
           'Este texto não autoriza merge, publicação nem encerramento.', '',
           '## 1. Identificação']
    out += _table(['Campo', 'Valor'], [
        ['SHA auditado', head], ['Status no Ledger', row['status']],
        ['No plano ativo', 'sim' if row['in_active_plan'] else 'não (histórica)'],
        ['Prioridade', row['priority'] or 'não registrada'],
        ['Dependências', ', '.join(row['dependencies']) or 'nenhuma declarada'],
        ['Reuso declarado', ', '.join(row['reuse']) or 'nenhum declarado']])
    out += ['', '## 2. Atividades e itens vinculados']
    out += _table(['Tipo', 'Qtde', 'Identificadores'], [
        [k, len(v), ', '.join(v[:60]) + (' …(+%d no register)' % (len(v) - 60) if len(v) > 60 else '')]
        for k, v in row['linked_items'].items()]) if row['linked_items'] else ['Nenhum item vinculado no register.']
    out += ['', '## 3. Artefatos existentes e intervenção']
    paths = {p: 'commit ' + c for p, c in (past or {}).get('present', {}).items()}
    for path in row['code']:
        paths.setdefault(path, 'cita a EXEC')
    if paths:
        out += _table(['Artefato', 'Origem do vínculo', 'Candidato em', 'Intervenção'], [
            [p, origin, ', '.join(open_changes.get(p, [])) or '-', 'A_DECIDIR: reutilizar, atualizar ou expandir']
            for p, origin in sorted(paths.items())])
    else:
        out += ['Nenhum artefato identificado. Antes de criar um novo, registrar a busca por equivalente.']
    if past is None:
        out += ['', 'Histórico de commits indisponível nesta execução.']
    elif past['absent']:
        out += ['', 'Citados no histórico e ausentes do HEAD: ' + ', '.join(past['absent'][:40])]
    out += ['', '## 4. Novos artefatos',
            'Nenhum autorizado por este texto. Criar somente com ausência de equivalente comprovada.']
    out += ['', '## 5. Automações e CI']
    out += _table(['Workflow', 'Passo'], [[s['workflow'], s['step']] for s in row['ci_steps']]) \
        if row['ci_steps'] else ['Nenhum passo de CI identifica esta EXEC.']
    out += ['', 'Testes que citam a EXEC: ' + (', '.join(row['tests']) or 'nenhum')]
    out += ['', '## 6. Critérios de encerramento']
    out += _table(['Critério', 'Descrição no Ledger', 'Status', 'Evidência exigida', 'Evidência registrada'], [
        [c['id'], c['description'] or '-', c['status'], REQUIRED[c['id']],
         '; '.join(str(e) for e in c['evidence'])[:300] or '-'] for c in row['criteria']])
    out += ['', '## 7. Auditoria de completude']
    out += ['Lacunas detectadas automaticamente: ' + (', '.join(row['gaps']) or 'nenhuma') + '.',
            'Citar a EXEC em código, teste ou CI não prova que o escopo está coberto.', '',
            '- [ ] Toda atividade tem artefato e teste, e todo artefato tem atividade',
            '- [ ] Cada artefato tem disposição decidida',
            '- [ ] Nenhuma funcionalidade anterior foi perdida',
            '- [ ] CI concluída com sucesso no SHA auditado',
            '- [ ] Parecer de auditor diferente do executor', '',
            '## 8. Certificado de conclusão',
            'Não emitido. Exige os 13 critérios como APROVADO, com evidência `caminho#sha256` conferida, '
            'ou NAO_APLICAVEL com justificativa, além do parecer independente.']
    return '\n'.join(out) + '\n'


def render(root):
    return json.dumps(build(root), ensure_ascii=False, indent=1, sort_keys=True) + '\n'


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--write', action='store_true', help='rebuild the derived register')
    parser.add_argument('--bodies', help='folder for one pull request body per EXEC')
    parser.add_argument('--candidate', action='append', default=[], help='label=git-ref of an open pull request')
    args = parser.parse_args(argv)
    root = Path.cwd()
    if args.write:
        (root / REGISTER).write_text(render(root), encoding='utf-8')
    matrix = build(root)
    if args.bodies:
        target = Path(args.bodies)
        target.mkdir(parents=True, exist_ok=True)
        head = _git(root, 'rev-parse', 'HEAD').decode().strip()
        changes = candidates(root, [c.split('=', 1) for c in args.candidate])
        for row in matrix['executions']:
            (target / (row['id'] + '.md')).write_text(body(row, head, history(root, row['id']), changes), encoding='utf-8')
    gaps = {}
    for row in matrix['executions']:
        for gap in row['gaps']:
            gaps[gap] = gaps.get(gap, 0) + 1
    print(json.dumps({'executions': len(matrix['executions']), 'active_plan': len(matrix['active_plan']), 'gaps': gaps}))


if __name__ == '__main__':
    main()
