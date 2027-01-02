"""Execute the reusable CHK templates. Observations stay candidates and the Ledger is not written."""
import hashlib
import json
import subprocess
from pathlib import Path

from tools.efx.criterion_templates import REUSABLE, load, validate_instance
from tools.efx.delivery_matrix import build

SCHEMA = 'governance/criteria/chk-instance.schema.json'
REQUEST = 'governance/criteria/chk-template-approval.request.json'
AUTOMATED = tuple('CHK-%02d' % number for number in (2, 3, 4, 5, 6, 7, 8, 9, 11))


def _json(root, path):
    return json.loads((Path(root) / path).read_text(encoding='utf-8'))


def _sha(payload):
    raw = json.dumps(payload, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8')
    return hashlib.sha256(raw).hexdigest()


def approval_request(root):
    """The twelve templates are submitted. This file is not the approval."""
    root = Path(root)
    request = _json(root, REQUEST)
    templates = load(root)
    if (request.get('status') != 'PENDING_TEMPLATE_APPROVAL' or request.get('approved')
            or request.get('decision') is not None or request.get('reviewer') is not None
            or request.get('formal_closure') or request.get('writes_ledger')
            or request.get('batch_execution_authorized')
            or request.get('template_ids') != [row['id'] for row in templates['templates']]
            or request.get('template_version') != templates.get('version')
            or request.get('excluded') != {'CHK-13': 'EXCEPTION_NOT_REUSABLE'}):
        raise ValueError('TEMPLATE_APPROVAL_INVALID')
    return request


def _layers(root):
    plan = _json(root, 'planning/p.m.master-plan.plan.json')
    found = {}
    for row in ((plan.get('identifier_reconciliation') or {}).get('links') or {}).get('layer') or []:
        refs = [row.get('owner')] + list(row.get('execution_refs') or [])
        for ref in refs:
            if ref:
                found.setdefault(ref, []).append(row['id'])
    return {key: sorted(set(value)) for key, value in found.items()}


def _observed(criterion, row):
    gaps = set(row['gaps'])
    if criterion == 'CHK-02':
        return {'subactivities': len(row['subactivities']), 'linked_kinds': len(row['linked_items'])}
    if criterion == 'CHK-03':
        return {'artifacts': len(row['owned_artifacts'])}
    if criterion == 'CHK-04':
        return {'dependencies': len(row['dependencies']), 'unknown': 'UNKNOWN_DEPENDENCY' in gaps}
    if criterion == 'CHK-05':
        return {'reuse_refs': len(row['reuse'])}
    if criterion == 'CHK-06':
        return {'contracts_executed': False, 'named_code': len(row['code'])}
    if criterion == 'CHK-07':
        return {'code_files': len(row['code'])}
    if criterion == 'CHK-08':
        return {'tests': len(row['tests'])}
    if criterion == 'CHK-09':
        return {'ci_steps': len(row['ci_steps']), 'successful_run': False}
    if criterion == 'CHK-11':
        return {'reconciled_per_exec': False}
    raise ValueError('NOT_AUTOMATED:' + criterion)


def _instance(templates, layers, row, template):
    criterion = template['id']
    recorded = next(item['status'] for item in row['criteria'] if item['id'] == criterion)
    if criterion in AUTOMATED:
        observed = _observed(criterion, row)
        qualification = 'CANDIDATE_OBSERVATION'
    else:
        observed = {'decision': None, 'confirmed': False}
        qualification = 'AWAITING_PERSON'
    artifact_refs = list(row['owned_artifacts']) if criterion == 'CHK-03' else []
    activity_refs = [item['id'] for item in row['subactivities']] if criterion == 'CHK-02' else []
    layer_refs = layers.get(row['id'], [])
    payload = {'execution_id': row['id'], 'criterion': criterion, 'observed': observed,
               'artifact_refs': artifact_refs, 'activity_refs': activity_refs, 'layer_refs': layer_refs}
    instance = {
        'execution_id': row['id'], 'criterion': criterion, 'order': template['order'],
        'mode': template['mode'], 'recorded_status': recorded, 'qualification': qualification,
        'result': 'HOLD', 'accepted': False, 'formal_closure': False, 'writes_ledger': False,
        'observed': observed, 'evidence_sha256': _sha(payload),
        'artifact_refs': artifact_refs, 'activity_refs': activity_refs, 'layer_refs': layer_refs,
    }
    validate_instance({'criterion': criterion, 'result': 'HOLD', 'status': recorded})
    return instance


def _semantic(schema, instance):
    if ([key for key in schema['required'] if key not in instance] or instance['result'] not in schema['result_allowed']
            or instance['qualification'] not in schema['qualification_allowed']
            or instance['accepted'] or instance['formal_closure'] or instance['writes_ledger']):
        raise ValueError('INSTANCE_SCHEMA:' + instance.get('execution_id', '') + ':' + instance.get('criterion', ''))
    payload = {key: instance[key] for key in
               ('execution_id', 'criterion', 'observed', 'artifact_refs', 'activity_refs', 'layer_refs')}
    if _sha(payload) != instance['evidence_sha256']:
        raise ValueError('EVIDENCE_SHA_MISMATCH')
    if instance['criterion'] == 'CHK-09' and instance['observed'].get('successful_run') is not False:
        raise ValueError('CI_RUN_NOT_AUTHENTICATED')
    if instance['criterion'] in ('CHK-06', 'CHK-11') and any(instance['observed'].values()):
        if instance['observed'].get('contracts_executed') or instance['observed'].get('reconciled_per_exec'):
            raise ValueError('UNPROVEN_SCOPE_MARKED_DONE')


def execute(root):
    """One instance per EXEC and reusable CHK. Nothing here is approved."""
    root = Path(root)
    approval_request(root)
    schema = _json(root, SCHEMA)
    if schema.get('formal_closure') or schema.get('writes_ledger') or schema.get('status') != 'SCHEMA_ONLY':
        raise ValueError('INSTANCE_SCHEMA_OVERREACH')
    templates = {row['id']: row for row in load(root)['templates']}
    layers = _layers(root)
    matrix = build(root)
    instances = [_instance(templates, layers, row, templates[criterion])
                 for row in matrix['executions'] for criterion in REUSABLE]
    for instance in instances:
        _semantic(schema, instance)
    return {'source_commit': subprocess.check_output(['git', '-C', str(root), 'rev-parse', 'HEAD'], text=True).strip(),
            'instances': instances, 'formal_closure': False, 'writes_ledger': False, 'approved': False}


def summary(root):
    document = execute(root)
    rows = document['instances']
    if len(rows) != 97 * len(REUSABLE):
        raise ValueError('INSTANCE_POPULATION')
    return {'instances': len(rows),
            'automated': sum(row['qualification'] == 'CANDIDATE_OBSERVATION' for row in rows),
            'awaiting_person': sum(row['qualification'] == 'AWAITING_PERSON' for row in rows),
            'accepted': sum(row['accepted'] for row in rows),
            'approved': 0,
            'successful_ci_runs': sum(row['observed'].get('successful_run') is True for row in rows),
            'formal_closure': False, 'writes_ledger': False,
            'source_commit': document['source_commit']}


def main():
    print(json.dumps(summary(Path('.')), sort_keys=True))


if __name__ == '__main__':
    main()
