"""Apply the official closure rule to historical executions without changing them.

Approval requires file:path#sha256 evidence that matches the bytes. A later CI
does not close a criterion, and the recorded historical status stays as it is.
"""
import json
from pathlib import Path

from validators.validate_registers import validate_evidence_reference

LEDGER = 'registers/execution/r.e.execution-ledger.register.json'
RULE = ('APROVADO exige evidência file:path#sha256 conferida. '
        'NAO_APLICAVEL exige justificativa. CI posterior não fecha. '
        'O estado histórico é preservado.')


def apply_official(root, low=1, high=46):
    root = Path(root)
    ledger = json.loads((root / LEDGER).read_text(encoding='utf-8'))
    entries = [row for row in ledger['entries'] if low <= int(row['id'][-6:]) <= high]
    if [int(row['id'][-6:]) for row in entries] != list(range(low, high + 1)):
        raise ValueError('HISTORICAL_POPULATION')
    closed = 0
    shared = {}
    specific = []
    for entry in entries:
        if entry.get('status') in {'CONCLUIDO', 'MERGED'}:
            raise ValueError('HISTORICAL_STATUS_CHANGED:' + entry['id'])
        later = (entry.get('historical_reconciliation') or {}).get('closure')
        for criterion in entry['formal_closure_check']['criteria']:
            state = criterion.get('status')
            evidence = criterion.get('evidence') or []
            verified = bool(evidence) and all(validate_evidence_reference(item, root) for item in evidence)
            if state == 'APROVADO' and verified:
                decision = 'FECHADO'
                closed += 1
            elif state == 'NAO_APLICAVEL' and str(criterion.get('justification') or '').strip():
                decision = 'NAO_APLICAVEL'
                closed += 1
            elif criterion['id'] == 'CHK-01' and state == 'PARCIAL':
                decision = 'MANTIDO_PARCIAL'
            else:
                decision = 'NAO_FECHADO'
            if criterion['id'] == 'CHK-13':
                specific.append({'id': entry['id'], 'status': entry['status'], 'criterion_status': state,
                                 'decision': decision, 'description': criterion.get('description'),
                                 'later_ci_not_closure': later != 'INFERIDA', 'formal_closure': False})
            else:
                bucket = shared.setdefault(criterion['id'], {'id': criterion['id'], 'description': criterion.get('description'),
                                                              'decisions': {}})
                bucket['decisions'][decision] = bucket['decisions'].get(decision, 0) + 1
    return {'low': low, 'high': high, 'rule': RULE, 'preserved_historical_status': True,
            'formal_closure': closed == len(entries) * 13 and closed > 0, 'executions': len(entries),
            'criteria': len(entries) * 13, 'closed_criteria': closed,
            'shared_criteria': [shared[key] for key in sorted(shared)],
            'specific_criteria': specific}
