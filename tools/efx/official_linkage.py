"""Bind existing pendencies to existing executions and attach open completion gates.

A link is official only when the source itself names an execution that exists.
No criterion is approved and no execution is created.
"""
import hashlib
import json
import re
import subprocess
from collections import Counter
from pathlib import Path

from tools.efx.individualization import expand
from validators.register_versions import latest

REGISTER = 'registers/execution/r.e.activity-linkage.register.json'
LEDGER = 'registers/execution/r.e.execution-ledger.register.json'
MASTER = 'planning/p.m.master-plan.plan.json'
ACTIVITIES = 'registers/activity-registry.v0.4.0.json'
HANDOFF = 'docs/handoff/efx-handoff-integral-v1.0.0.md'
PLAN = 'docs/planning/efx-global-completion-candidate-v0.1.0.md'
EXECUTION = re.compile(r'EXEC-\d{6}')
NAMED_ACTIVITY_OWNER = {
    'M01-INVENTORY': 'EXEC-000069', 'M01-CLASSIFICATION': 'EXEC-000071', 'M01-PILOTS': 'EXEC-000065',
    'M01-CHECKPOINTS': 'EXEC-000095', 'M01-LAB-INVENTORY': 'EXEC-000069', 'M02-NORMS': 'EXEC-000086',
    'M03-FOUNDATION': 'EXEC-000063', 'M04-CONTRACTS': 'EXEC-000093', 'M05-KERNEL': 'EXEC-000067',
    'M06-CI': 'EXEC-000094', 'M07-TESTS': 'EXEC-000064', 'M08-AUDIT': 'EXEC-000075',
}


def _load(root, path):
    return json.loads((Path(root) / path).read_text(encoding='utf-8'))


def _exception_template_id(description):
    digest = hashlib.sha256((description or '').encode('utf-8')).hexdigest()[:12]
    return 'CHK-EXC-13-' + digest


def _tracked(root):
    raw = subprocess.check_output(['git', '-C', str(root), 'ls-files', '-z'])
    return set(filter(None, raw.decode('utf-8', 'surrogateescape').split('\0')))


def _population(ledger):
    rows = {}
    plans = [entry['completion_plan'] for entry in ledger['entries'] if entry.get('completion_plan', {}).get('items')]
    for row in list(ledger['entries']) + (plans[-1]['items'] if plans else []):
        rows[row['id']] = {**rows.get(row['id'], {}), **row}
    return rows


def _gate(owner, population):
    criteria = ((population.get(owner) or {}).get('formal_closure_check') or {}).get('criteria') or []
    open_ids = [row['id'] for row in criteria if row.get('status') not in {'APROVADO', 'NAO_APLICAVEL'} or not row.get('evidence')]
    return {'id': 'GATE-' + owner, 'execution': owner, 'criteria': len(criteria), 'open': open_ids,
            'linked': True, 'satisfied': False, 'formal_closure': False}


def _binding(kind, identifier, owner, basis, known, population):
    official = basis == 'DECLARED' and owner in known
    return {'kind': kind, 'id': identifier, 'owner': owner if owner in known else None,
            'link_basis': basis if owner in known else 'ABSENT', 'official': official,
            'certified': False, 'formal_closure': False,
            'gate': _gate(owner, population) if owner in known else None}


def build(root):
    root = Path(root)
    ledger, master = _load(root, LEDGER), _load(root, MASTER)
    matrix_path = latest(root, 'normative-matrix').relative_to(root).as_posix()
    registry, norms = _load(root, ACTIVITIES), _load(root, matrix_path)
    population = _population(ledger)
    known = set(population)
    tracked = _tracked(root)
    links = (master.get('identifier_reconciliation') or {}).get('links') or {}
    owners = {row['id']: row.get('owner') for row in master.get('activities') or []}
    bindings = []

    def add(kind, identifier, owner, basis):
        bindings.append(_binding(kind, identifier, owner, basis, known, population))

    for row in links.get('vertical', []) + links.get('layer', []) + links.get('module', []):
        kind = {'E': 'VERTICAL', 'H': 'LAYER', 'M': 'MODULE'}[row['id'][:1]]
        add(kind, row['id'], row.get('owner'), 'DECLARED')
    for row in links.get('group', []):
        for name in expand(row['id']):
            add('GROUP_MEMBER', name, row.get('owner'), 'DECLARED')
    for row in master.get('activities') or []:
        add('FRONT', row['id'], row.get('owner'), 'DECLARED')
    handoff = (root / HANDOFF).read_text(encoding='utf-8')
    source_holds = set()
    for line in handoff.splitlines():
        if not line.startswith('| AUT-'):
            continue
        cells = [cell.strip() for cell in line.strip('|').split('|')]
        if cells[-1] == 'HOLD_MAPPING':
            source_holds.add(cells[0])
        named = EXECUTION.search(cells[2])
        add('AUT_REQUIREMENT', cells[0], named.group(0) if named else 'EXEC-000094', 'DECLARED' if named else 'GROUP_OWNER')
    for line in handoff.splitlines():
        text = line[line.index('A01 EXEC'):] if 'A01 EXEC' in line else line
        if text.startswith('PT01 ') or text.startswith('G01 ') or text.startswith('A01 EXEC'):
            for item in re.split(r';\s*', text):
                match = re.match(r'^(A|PT|G)(\d{2})\s+', item)
                if match:
                    prefix = match.group(1)
                    add({'A': 'AUTOMATION_FRONT', 'PT': 'TECHNICAL_PENDING', 'G': 'GLOBAL_GATE'}[prefix],
                        prefix + match.group(2), {'A': 'EXEC-000067', 'PT': 'EXEC-000075', 'G': 'EXEC-000075'}[prefix],
                        'GROUP_OWNER')
    plan = (root / PLAN).read_text(encoding='utf-8')
    for line in plan.splitlines():
        if re.match(r'^\| H\d{2}\.\d{2} ', line):
            cells = [cell.strip() for cell in line.strip('|').split('|')]
            numbers = re.findall(r'\d+', cells[2])
            owner = 'EXEC-%06d' % int(numbers[0]) if numbers else None
            add('PLAN_PACKAGE', cells[0], owner, 'DECLARED' if owner else 'ABSENT')
        if re.match(r'^- EXEC-\d{6}-A\d{2}-T\d{2}:', line):
            key = line[2:].split(':', 1)[0]
            add('EXEC_SUBACTIVITY', key, key[:11], 'DECLARED')
    for index, _detail in enumerate(master.get('pending') or []):
        add('MASTER_PENDING', 'PENDING-%02d' % (index + 1), 'EXEC-000075', 'GROUP_OWNER')
    for key in sorted((master.get('policies') or {})):
        add('POLICY', key, 'EXEC-000063', 'GROUP_OWNER')
    for pilot in master.get('pilots') or []:
        add('PILOT', pilot.get('id'), 'EXEC-000065', 'GROUP_OWNER')
    for source in norms.get('source_catalog') or []:
        add('NORMATIVE_SOURCE', source.get('id'), 'EXEC-000086', 'GROUP_OWNER')

    activities = []
    for row in registry['activities']:
        owner = owners.get(row['id']) or NAMED_ACTIVITY_OWNER.get(row['id'])
        basis = 'DECLARED' if row['id'] in owners else 'SUBJECT_AFFINITY'
        present, absent = [], []
        for path in row.get('artifact_refs') or []:
            (present if path in tracked else absent).append(path)
        criteria = [{'id': item['id'], 'status': item.get('status'), 'gate': 'GATE-' + owner if owner in known else None,
                     'satisfied': False, 'formal_closure': False} for item in row.get('closure_criteria') or []]
        activities.append({'id': row['id'], 'owner': owner if owner in known else None,
                           'link_basis': basis if owner in known else 'ABSENT',
                           'official': basis == 'DECLARED' and owner in known,
                           'artifacts': present, 'missing_artifacts': absent,
                           'gate': _gate(owner, population) if owner in known else None,
                           'closure_criteria': criteria, 'certified': False, 'formal_closure': False})
    bindings.sort(key=lambda row: (row['kind'], row['id']))
    members = {row['id'] for row in bindings if row['kind'] == 'GROUP_MEMBER'}
    review_owner = owners['M01-R14']
    if review_owner not in known:
        raise ValueError('MISSING_REQUIREMENT_REVIEW_OWNER')
    for row in bindings:
        if row['kind'] in {'AUTOMATION_FRONT', 'TECHNICAL_PENDING', 'GLOBAL_GATE'} and row['id'] in members:
            row['disposition'] = 'RETAINED_DUPLICATE'
            row['reason'] = 'O mesmo identificador permanece, já reconciliado como membro do grupo.'
            row['retained_as'] = 'GROUP_MEMBER:' + row['id']
        elif (row['kind'] == 'AUT_REQUIREMENT' and row['id'] in source_holds
              and row['id'] != 'AUT-15.01'):  # existing security review route below
            row.update(owner=review_owner, link_basis='REVIEW_ONLY', official=False, gate=None,
                       disposition='HOLD_MAPPING', reason='Mapeamento pendente no handoff. A EXEC de gestão não comprova implementação.')
        elif row['kind'] == 'AUT_REQUIREMENT' and row['id'] == 'AUT-21.03':
            row['disposition'] = 'RETAINED_PROHIBITED'
            row['reason'] = 'A regra operacional proíbe criar branch. O requisito permanece registrado e não vira atividade.'
        else:
            if row['id'] == 'AUT-15.01':
                row['owner'], row['link_basis'], row['official'] = 'EXEC-000083', 'SCOPE_RECONCILED', False
                row['gate'] = _gate('EXEC-000083', population)
            elif row['id'] == 'AUT-21.08':
                row['owner'], row['link_basis'], row['official'] = 'EXEC-000089', 'SCOPE_RECONCILED', False
                row['gate'] = _gate('EXEC-000089', population)
            elif row['kind'] == 'AUT_REQUIREMENT' and row['id'].startswith('AUT-22.'):
                row['owner'], row['link_basis'], row['official'] = 'EXEC-000069', 'SCOPE_RECONCILED', False
                row['gate'] = _gate('EXEC-000069', population)
            row['disposition'] = 'RECONCILED'
            row['reason'] = 'Dono existente registrado. O gate de conclusão permanece aberto.'
    activities.sort(key=lambda row: row['id'])
    for row in activities:
        if row['id'] == 'M01-LAB-INVENTORY':
            row['disposition'] = 'RETAINED_SUPERSEDED'
            row['reason'] = 'Snapshot antigo de laboratório, mantido e apontando para o inventário corrente.'
            row['superseded_by'] = 'M01-INVENTORY'
        else:
            row['disposition'] = 'RECONCILED'
            row['reason'] = 'Atividade mantida na EXEC dona.'
            if not row['artifacts']:
                row['artifact_gap'] = 'NO_DECLARED_ARTIFACT'
    executions = []
    criteria_by_status = Counter()
    criterion_definitions = {}
    exception_templates = {}
    for number in range(1, 98):
        identifier = 'EXEC-%06d' % number
        source = population.get(identifier, {})
        criteria = ((source.get('formal_closure_check') or {}).get('criteria') or [])
        criteria_statuses = {item['id']: item.get('status') for item in criteria}
        criteria_by_status.update(criteria_statuses.values())
        for item in criteria:
            record = criterion_definitions.setdefault(item['id'], {})
            definition = item.get('description')
            executions_for_definition = record.setdefault(definition, [])
            executions_for_definition.append(identifier)
            if item['id'] == 'CHK-13':
                template_id = _exception_template_id(definition)
                template = exception_templates.setdefault(template_id, {
                    'id': template_id, 'source_criterion': 'CHK-13', 'description': definition,
                    'instances': [],
                })
                template['instances'].append({
                    'execution': identifier, 'status': item.get('status'),
                    'evidence_recorded': bool(item.get('evidence')),
                })
        criterion_instances = [
            {'id': _exception_template_id(item.get('description')) if item['id'] == 'CHK-13' else item['id'],
             'source_criterion': item['id'],
             'classification': 'EXCEPTION' if item['id'] == 'CHK-13' else 'STANDARD',
             'status': item.get('status'), 'evidence_recorded': bool(item.get('evidence'))}
            for item in criteria
        ]
        open_criteria = [item['id'] for item in criteria if item.get('status') not in {'APROVADO', 'NAO_APLICAVEL'} or not item.get('evidence')]
        if number <= 15:
            reconciliation, review = 'ABSORBED_BY_HISTORICAL_REVIEW', 'EXEC-000048'
        elif number <= 46:
            reconciliation, review = 'ABSORBED_BY_HISTORICAL_REVIEW', 'EXEC-000049'
        elif source.get('status') == 'MERGED':
            reconciliation, review = 'INCORPORATED_CRITERIA_OPEN', None
        else:
            reconciliation, review = 'OPEN', None
        executions.append({'id': identifier, 'status': source.get('status'), 'reconciliation': reconciliation,
                           'review_owner': review, 'criteria': len(criteria), 'criterion_statuses': criteria_statuses,
                           'criterion_instances': criterion_instances,
                           'open_criteria': len(open_criteria),
                           'linked': sum(row['owner'] == identifier and row['disposition'] == 'RECONCILED' for row in bindings),
                           'retained': sum(str(row['disposition']).startswith('RETAINED') and row['owner'] == identifier for row in bindings),
                           'certified': False, 'formal_closure': False, 'conclusion': 'NOT_CERTIFIED'})
    from tools.efx.historical_closure import apply_official
    historical = {'001-015': apply_official(root, 1, 15), '016-046': apply_official(root, 16, 46)}
    for item in historical.values():
        item.pop('specific_criteria', None)
        item.pop('shared_criteria', None)
    head = subprocess.check_output(['git', '-C', str(root), 'rev-parse', 'HEAD'], text=True).strip()
    retained = [row for row in bindings if str(row['disposition']).startswith('RETAINED')]
    holds = sum(row['disposition'] == 'HOLD_MAPPING' for row in bindings)
    status = 'RECONCILIATION_PENDING_MAPPING' if holds else 'RECONCILIATION_CLOSED_GATES_OPEN'
    criteria_by_status = {key: criteria_by_status.get(key, 0)
                          for key in ('PENDENTE', 'PARCIAL', 'APROVADO', 'NAO_APLICAVEL')}
    criterion_reuse = [
        {'id': criterion_id,
         'classification': 'STANDARD' if criterion_id != 'CHK-13' else 'EXCEPTION',
         'execution_count': sum(len(ids) for ids in definitions.values()),
         'description_variants': len(definitions), 'definition_reusable': len(definitions) == 1,
         'reusable_definition_variants': sum(len(ids) > 1 for ids in definitions.values()),
         'reusable_execution_count': sum(len(ids) for ids in definitions.values() if len(ids) > 1),
         'definitions': [{'description': description, 'execution_count': len(ids),
                          'template_id': _exception_template_id(description) if criterion_id == 'CHK-13' else criterion_id,
                          'reusable': len(ids) > 1, 'executions': ids}
                         for description, ids in sorted(definitions.items(), key=lambda item: str(item[0]))]}
        for criterion_id, definitions in sorted(criterion_definitions.items())
    ]
    for template in exception_templates.values():
        template['execution_count'] = len(template['instances'])
        template['reusable'] = template['execution_count'] > 1
    exception_templates = sorted(exception_templates.values(), key=lambda row: row['id'])
    return {'version': '0.3.4', 'status': status, 'certified': False, 'formal_closure': False,
            'source_commit': head, 'bindings': bindings, 'activities': activities, 'executions': executions,
            'criterion_reuse': criterion_reuse, 'exception_templates': exception_templates,
            'historical_closure': historical,
            'counts': {'bindings': len(bindings), 'official': sum(row['official'] for row in bindings),
                       'reconciled': sum(row['disposition'] == 'RECONCILED' for row in bindings),
                       'retained': len(retained), 'discarded': 0, 'hold_mapping': holds,
                       'activities': len(activities),
                       'activities_reconciled': sum(row['disposition'] == 'RECONCILED' for row in activities),
                       'activities_retained': sum(str(row['disposition']).startswith('RETAINED') for row in activities),
                       'activities_discarded': 0,
                       'activities_with_artifacts': sum(bool(row['artifacts']) for row in activities),
                       'gates_satisfied': sum(bool(row['gate'] and row['gate']['satisfied']) for row in activities),
                       'executions': len(executions),
                       'executions_certified': sum(row['certified'] for row in executions),
                       'criteria_total': sum(criteria_by_status.values()),
                       'criteria_by_status': criteria_by_status,
                       'criteria_reusable': sum(row['classification'] == 'STANDARD' for row in criterion_reuse),
                       'exception_templates': len(exception_templates),
                       'exception_instances': sum(row['execution_count'] for row in exception_templates),
                       'reusable_exception_templates': sum(row['reusable'] for row in exception_templates),
                       'historical_criteria_closed': sum(item['closed_criteria'] for item in historical.values()),
                       'deliverables_not_individually_bound': sum(len(pilot.get('documentation') or []) for pilot in master.get('pilots') or [])}}


def write(root):
    document = build(root)
    target = Path(root) / REGISTER
    target.write_text(json.dumps(document, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return document
