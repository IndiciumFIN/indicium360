"""Reusable CHK templates. A valid template is not an executed or approved criterion."""
import json
from pathlib import Path

from tools.efx.delivery_matrix import REQUIRED
from tools.efx.qualification import CRITERION_ROUTES

TEMPLATE = 'governance/criteria/chk-reusable.templates.json'
REUSABLE = tuple('CHK-%02d' % number for number in range(1, 13))
SLOTS = {
    'HUMAN_ASSISTED': (['execution_id', 'included', 'excluded', 'responsible', 'decision'], ['responsible', 'decision']),
    'AUTOMATED_CANDIDATE': (['execution_id', 'mechanism_ref', 'observed', 'result'], []),
    'HUMAN_REQUIRED': (['execution_id', 'dossier_ref', 'reviewer', 'decision'], ['reviewer', 'decision']),
}


def load(root):
    return json.loads((Path(root) / TEMPLATE).read_text(encoding='utf-8'))


def check(root):
    """Fail closed if a reusable template drifts from the criterion routes or claims approval."""
    root = Path(root)
    document = load(root)
    if (document.get('formal_closure') or document.get('publication_authorized')
            or document.get('writes_ledger') or document.get('batch_execution_authorized')
            or document.get('status') != 'TEMPLATE_NOT_EXECUTED'):
        raise ValueError('TEMPLATE_OVERREACH')
    if document.get('excluded') != {'CHK-13': 'EXCEPTION_NOT_REUSABLE'}:
        raise ValueError('CHK13_MUST_STAY_EXCEPTION')
    ci = document.get('ci') or {}
    workflow = (root / ci.get('workflow', '')).read_text(encoding='utf-8')
    if (ci.get('parallel_workflow') or ci.get('governance_command') not in workflow
            or ci.get('test_command') not in workflow):
        raise ValueError('CI_HOOK_MISSING')
    rows = document.get('templates') or []
    if [row.get('id') for row in rows] != list(REUSABLE):
        raise ValueError('TEMPLATE_ORDER')
    for row in rows:
        family, mode = CRITERION_ROUTES[row['id']]
        slots, human = SLOTS[mode]
        source = row.get('source')
        if (row.get('family') != family or row.get('mode') != mode or row.get('order') != int(row['id'][-2:])
                or row.get('acceptance') != REQUIRED[row['id']] or row.get('slots') != slots
                or row.get('human_slots') != human or row.get('result_policy') != 'HOLD_UNTIL_BATCH'
                or row.get('can_approve') or row.get('writes_ledger') or row.get('formal_closure')):
            raise ValueError('TEMPLATE_MISMATCH:' + row['id'])
        if mode == 'AUTOMATED_CANDIDATE' and not (root / source).is_file():
            raise ValueError('TEMPLATE_SOURCE_MISSING:' + row['id'])
        if mode != 'AUTOMATED_CANDIDATE' and source is not None:
            raise ValueError('HUMAN_TEMPLATE_HAS_SOURCE:' + row['id'])
    return {'templates': len(rows), 'batch_execution_authorized': False, 'formal_closure': False,
            'writes_ledger': False, 'ci_command': ci.get('direct_command')}


def validate_instance(row):
    """A batch may record a status the ledger already has. It may not create a new approval."""
    if row.get('criterion') not in REUSABLE:
        raise ValueError('NOT_REUSABLE')
    if row.get('result') not in (None, 'HOLD'):
        raise ValueError('PREMATURE_CRITERION_RESULT')
    if row.get('status') not in (None, 'PENDENTE', 'PARCIAL', 'APROVADO', 'NAO_APLICAVEL'):
        raise ValueError('PREMATURE_CRITERION_STATUS')
    if row.get('formal_closure') or row.get('approved') or row.get('writes_ledger'):
        raise ValueError('PREMATURE_CRITERION_CLOSURE')
    return {'accepted': False, 'status': 'HOLD_UNTIL_BATCH', 'formal_closure': False, 'writes_ledger': False}


def main():
    print(json.dumps(check(Path('.')), sort_keys=True))


if __name__ == '__main__':
    main()
