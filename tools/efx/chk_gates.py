"""Each CHK has its own gate. Closing that gate writes the ledger. Certification waits for all thirteen."""
import json
from pathlib import Path

from tools.efx.delivery_matrix import _closed

LEDGER = 'registers/execution/r.e.execution-ledger.register.json'
CHK = tuple('CHK-%02d' % number for number in range(1, 14))


def closed(criterion, root):
    return _closed(criterion, root)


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
    """Persist one concluded CHK. An open gate is not written."""
    check = entry['formal_closure_check']
    row = next(item for item in check['criteria'] if item['id'] == criterion_id)
    if not closed(row, root):
        raise ValueError('GATE_OPEN:' + entry['id'] + ':' + criterion_id)
    if row.get('gate', {}).get('closed') is True:
        return {'execution_id': entry['id'], 'criterion': criterion_id, 'written': False}
    row['gate'] = {'id': criterion_id, 'closed': True, 'formal_closure': True}
    return {'execution_id': entry['id'], 'criterion': criterion_id, 'written': True}


def certify(entry, root):
    """The execution is certified only after every individual CHK gate has been written."""
    check = entry.get('formal_closure_check') or {}
    rows = check.get('criteria') or []
    if len(rows) != len(CHK) or {row['id'] for row in rows} != set(CHK):
        return False
    if not all(closed(row, root) and row.get('gate', {}).get('closed') is True for row in rows):
        return False
    check['certified'] = True
    return True


def apply(ledger, root):
    writes, certified = [], []
    for entry in _targets(ledger):
        check = entry.get('formal_closure_check')
        if not isinstance(check, dict):
            continue
        for row in check.get('criteria') or []:
            if closed(row, root):
                outcome = close_gate(entry, row['id'], root)
                if outcome['written']:
                    writes.append(outcome)
        if certify(entry, root):
            certified.append(entry['id'])
    return {'writes': writes, 'certified': certified}


def apply_file(root):
    """Write the ledger only when at least one gate concluded."""
    root = Path(root)
    path = root / LEDGER
    original = path.read_bytes()
    ledger = json.loads(original)
    result = apply(ledger, root)
    result['file_written'] = False
    if result['writes'] or result['certified']:
        path.write_text(json.dumps(ledger, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        result['file_written'] = True
        return result
    if path.read_bytes() != original:
        raise ValueError('LEDGER_MUTATED_WITHOUT_CLOSURE')
    return result


def measure(executions):
    """Count gates that would be written. An open CHK contributes nothing."""
    closed_count = certified = gates = 0
    for execution in executions:
        rows = execution['criteria']
        gates += len(rows)
        done = sum(bool(row['closed']) for row in rows)
        closed_count += done
        if rows and done == len(rows):
            certified += 1
    return {'gates': gates, 'closed': closed_count, 'certified_executions': certified,
            'ledger_writes_due': closed_count}
