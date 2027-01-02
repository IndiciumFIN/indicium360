"""Each CHK has its own gate. A concluded gate becomes a candidate ledger operation.

The canonical ledger is never written here. JOB008 applies the candidate in an
isolated transaction, together with the Master pointers and the Counter patch.
Certification requires all thirteen gates. An execution made only of
NAO_APLICAVEL also needs a verified authorization. Evidence hashes prove bytes,
not meaning, and this module does not authenticate a reviewer.
"""
import json
from pathlib import Path

from tools.efx.delivery_matrix import _closed
from validators.validate_registers import validate_evidence_reference

LEDGER = 'registers/execution/r.e.execution-ledger.register.json'
CHK = tuple('CHK-%02d' % number for number in range(1, 14))


def closed(criterion, root):
    return _closed(criterion, root)


def _gate_value(criterion_id):
    return {'id': criterion_id, 'closed': True, 'formal_closure': True,
            'evidence_scope': 'INTEGRITY_ONLY', 'reviewer_authenticated': False}


def _targets(ledger):
    plans = [entry['completion_plan'] for entry in ledger['entries']
             if entry.get('completion_plan', {}).get('items')]
    plan = {item['id']: item for item in (plans[-1]['items'] if plans else [])}
    chosen = {}
    for entry in ledger['entries']:
        chosen[entry['id']] = plan.get(entry['id'], entry)
    for item in plan.values():
        chosen.setdefault(item['id'], item)
    return [chosen[key] for key in sorted(chosen)]


def close_gate(entry, criterion_id, root):
    """Record one concluded CHK on the entry object. An open or certified gate is refused."""
    check = entry['formal_closure_check']
    if check.get('certified') is True:
        raise ValueError('ALREADY_CERTIFIED:' + entry['id'])
    row = next(item for item in check['criteria'] if item['id'] == criterion_id)
    if not closed(row, root):
        raise ValueError('GATE_OPEN:' + entry['id'] + ':' + criterion_id)
    if row.get('gate', {}).get('closed') is True:
        return {'execution_id': entry['id'], 'criterion': criterion_id, 'written': False}
    row['gate'] = _gate_value(criterion_id)
    return {'execution_id': entry['id'], 'criterion': criterion_id, 'written': True}


def _authorized(authorization, root):
    return isinstance(authorization, str) and validate_evidence_reference(authorization, Path(root))


def certify(entry, root, authorization=None):
    """Certify only after every individual gate is recorded. All-not-applicable needs authorization."""
    check = entry.get('formal_closure_check') or {}
    if check.get('certified') is True:
        return True
    rows = check.get('criteria') or []
    if len(rows) != len(CHK) or {row['id'] for row in rows} != set(CHK):
        return False
    if not all(closed(row, root) and row.get('gate', {}).get('closed') is True for row in rows):
        return False
    if all(row.get('status') == 'NAO_APLICAVEL' for row in rows) and not _authorized(authorization, root):
        return False
    check['certified'] = True
    return True


def _location(entry, item):
    if item and (item.get('formal_closure_check') or {}).get('criteria'):
        return item
    return entry


def gate_operations(ledger, root, authorization=None):
    """Operations for gates already concluded. The active plan wins when both copies exist."""
    holders = [(index, entry) for index, entry in enumerate(ledger['entries'])
               if entry.get('completion_plan', {}).get('items')]
    plan = {}
    if holders:
        holder_index, holder = holders[-1]
        for item_index, item in enumerate(holder['completion_plan']['items']):
            plan[item['id']] = (holder_index, item_index, item)
    operations = []
    for entry_index, entry in enumerate(ledger['entries']):
        if entry['id'] in plan:
            plan_index, item_index, item = plan.pop(entry['id'])
            target = _location(entry, item)
            pointer = (f'/entries/{plan_index}/completion_plan/items/{item_index}' if target is item
                       else f'/entries/{entry_index}')
        else:
            target, pointer = entry, f'/entries/{entry_index}'
        operations.extend(_operations_for(target, pointer, root, authorization))
    for identity in sorted(plan):
        plan_index, item_index, item = plan[identity]
        operations.extend(_operations_for(
            item, f'/entries/{plan_index}/completion_plan/items/{item_index}', root, authorization))
    return operations


def _operations_for(entry, pointer, root, authorization):
    check = entry.get('formal_closure_check')
    if not isinstance(check, dict) or check.get('certified') is True:
        return []
    criteria = check.get('criteria') or []
    operations = []
    newly = set()
    for index, row in enumerate(criteria):
        if row.get('gate', {}).get('closed') is True or not closed(row, root):
            continue
        newly.add(row['id'])
        operations.append({'op': 'add', 'path': f'{pointer}/formal_closure_check/criteria/{index}/gate',
                           'value': _gate_value(row['id'])})
    if _ready(criteria, root, newly, authorization):
        operations.append({'op': 'add', 'path': f'{pointer}/formal_closure_check/certified', 'value': True})
    return operations


def _ready(criteria, root, newly, authorization):
    if len(criteria) != len(CHK) or {row['id'] for row in criteria} != set(CHK):
        return False
    def done(row):
        return row['id'] in newly or (closed(row, root) and row.get('gate', {}).get('closed') is True)
    if not all(done(row) for row in criteria):
        return False
    if all(row.get('status') == 'NAO_APLICAVEL' for row in criteria):
        return _authorized(authorization, root)
    return True


def apply(ledger, root, authorization=None):
    """Mutate only the supplied object. The canonical file is not this function's concern."""
    writes, certified = [], []
    for entry in _targets(ledger):
        check = entry.get('formal_closure_check')
        if not isinstance(check, dict) or check.get('certified') is True:
            continue
        for row in check.get('criteria') or []:
            if closed(row, root):
                outcome = close_gate(entry, row['id'], root)
                if outcome['written']:
                    writes.append(outcome)
        if certify(entry, root, authorization):
            certified.append(entry['id'])
    return {'writes': writes, 'certified': certified}


def apply_file(root, authorization=None):
    """Never write the canonical ledger. An authorization only marks a candidate."""
    root = Path(root)
    path = root / LEDGER
    original = path.read_bytes()
    authorized = _authorized(authorization, root)
    operations = gate_operations(json.loads(original), root, authorization if authorized else None)
    if path.read_bytes() != original:
        raise ValueError('LEDGER_MUTATED_WITHOUT_CLOSURE')
    return {'writes': operations, 'certified': [op for op in operations if op['path'].endswith('/certified')],
            'file_written': False, 'canonical_mutation': False,
            'status': 'CANDIDATE_ONLY' if authorized else 'AUTHORIZATION_REQUIRED'}


def measure(executions):
    """An execution counts as certified only when its thirteen distinct CHKs are closed."""
    closed_count = certified = gates = 0
    for execution in executions:
        rows = execution['criteria']
        identities = [row['id'] for row in rows]
        gates += len(rows)
        done = sum(bool(row['closed']) for row in rows)
        closed_count += done
        if (len(rows) == len(CHK) and len(set(identities)) == len(CHK) and set(identities) == set(CHK)
                and done == len(CHK)):
            certified += 1
    return {'gates': gates, 'closed': closed_count, 'certified_executions': certified,
            'ledger_writes_due': closed_count}
