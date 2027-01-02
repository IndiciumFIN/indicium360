"""Build CHK evidence from the tree. A gap is recorded. It is not an approval.

CHK-03 evidence is the blob list of the execution's stable owned files. The
ledger receives that evidence only when every blob matches HEAD. Human checks
and failed checks stay open. Volatile registers are never cited.
"""
import hashlib
import json
import subprocess
from pathlib import Path

from tools.efx.chk_gates import LEDGER, _targets, close_gate
from tools.efx.chk_semantics import VOLATILE, evaluate_all
from tools.efx.delivery_matrix import build

ROOT_EVIDENCE = Path('audit/chk-evidence')


def _blob(root, path):
    return subprocess.check_output(
        ['git', '-C', str(root), 'hash-object', '--', path], text=True).strip()


def chk03_document(execution, root):
    root = Path(root)
    paths = [path for path in execution.get('owned_artifacts') or [] if path not in VOLATILE]
    artifacts = []
    for path in paths:
        file = root / path
        if file.is_symlink() or not file.is_file():
            return None
        try:
            blob = _blob(root, path)
            head = subprocess.check_output(
                ['git', '-C', str(root), 'rev-parse', 'HEAD:' + path],
                text=True, stderr=subprocess.DEVNULL).strip()
        except subprocess.CalledProcessError:
            return None
        if blob != head:
            return None
        artifacts.append({'path': path, 'blob': blob})
    if not artifacts:
        return None
    return {'version': '1.0.0', 'execution': execution['id'], 'criterion': 'CHK-03',
            'result': 'PASS', 'rule': 'STABLE_ARTIFACT_BLOBS', 'artifacts': artifacts,
            'formal_closure': False, 'reviewer_authenticated': False, 'writes_ledger': False}


def _write(root, relative, document):
    target = Path(root) / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(document, ensure_ascii=False, indent=2) + '\n'
    target.write_text(payload, encoding='utf-8')
    digest = hashlib.sha256(payload.encode()).hexdigest()
    return f'file:{relative}#sha256:{digest}'


def write_gaps(root):
    """One catalogue of the checks that do not pass. It cannot close a gate."""
    rows = [{'execution': row['execution_id'], 'criterion': row['criterion'],
             'verdict': row['verdict'], 'gaps': row['gaps']}
            for row in evaluate_all(root)['rows'] if not row['semantic_ok']]
    document = {'version': '1.0.0', 'result': 'GAP', 'rows': rows,
                'formal_closure': False, 'writes_ledger': False}
    return _write(root, 'audit/chk-evidence/gaps.json', document)


def scope_boundaries(root):
    root = Path(root)
    ledger = json.loads((root / LEDGER).read_text(encoding='utf-8'))
    boundaries = {}
    for entry in _targets(ledger):
        activity = str(entry.get('activity') or entry.get('title') or '').strip()
        scope = str(entry.get('scope') or '').strip()
        included = scope or activity
        if included:
            boundaries[entry['id']] = {'activity': activity, 'included': included,
                                       'delimitation': 'SCOPE_RECORDED' if scope else 'ACTIVITY_ONLY'}
    return boundaries


def write_chk01(root, confirmed=False):
    """Record the scope already written on each execution."""
    root = Path(root)
    rows = []
    for execution, row in sorted(scope_boundaries(root).items()):
        rows.append({'execution': execution, 'included': row['included'], 'activity': row['activity'],
                     'excluded': None, 'delimitation': row['delimitation'],
                     'responsible': 'mantenedor' if confirmed else None,
                     'decision': 'CONFIRMADO' if confirmed else None})
    document = {'version': '1.0.0', 'criterion': 'CHK-01',
                'result': 'CONFIRMED' if confirmed else 'RECORDED_NOT_CONFIRMED',
                'decision_text': 'Os 97, inclusive o título da atividade' if confirmed else None,
                'decided_at': '2027-01-02' if confirmed else None,
                'rows': rows, 'formal_closure': False, 'reviewer_authenticated': False,
                'writes_ledger': False}
    return _write(root, 'audit/chk-evidence/CHK-01.json', document)


def _chk01_holders(ledger):
    """The copy that actually carries CHK-01. A plan stub must not hide it."""
    chosen = {}

    def consider(node):
        if not isinstance(node, dict) or not str(node.get('id', '')).startswith('EXEC-'):
            return
        check = node.get('formal_closure_check')
        if not isinstance(check, dict):
            return
        if any(item.get('id') == 'CHK-01' for item in check.get('criteria') or []):
            chosen[node['id']] = node

    for entry in ledger.get('entries') or []:
        consider(entry)
        for item in (entry.get('completion_plan') or {}).get('items') or []:
            consider(item)
    return [chosen[key] for key in sorted(chosen)]


def confirm_chk01(root):
    """Close CHK-01 after the maintainer accepts the recorded boundary. The execution stays uncertified."""
    root = Path(root)
    reference = write_chk01(root, confirmed=True)
    ledger = json.loads((root / LEDGER).read_text(encoding='utf-8'))
    closed = []
    for entry in _chk01_holders(ledger):
        row = next(item for item in entry['formal_closure_check']['criteria'] if item.get('id') == 'CHK-01')
        row['status'] = 'APROVADO'
        row['evidence'] = [reference]
        close_gate(entry, 'CHK-01', root)
        closed.append(entry['id'])
        if entry.get('formal_closure_check', {}).get('certified') is True:
            raise ValueError('EXEC_CERTIFIED_BY_ONE_GATE:' + entry['id'])
    if closed:
        (root / LEDGER).write_text(json.dumps(ledger, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return closed


def execute_chk02(root):
    """Run CHK-02 on every execution. A missing activity matrix stays a gap."""
    root = Path(root)
    from tools.efx.chk_semantics import evaluate
    executions = build(root)['executions']
    certificates = {row['id']: row['certificate'] for row in executions}
    rows = []
    for execution in executions:
        verdict = next(item for item in evaluate(execution, certificates, root) if item['criterion'] == 'CHK-02')
        rows.append({'execution': execution['id'],
                     'result': 'PASS' if verdict['semantic_ok'] else 'GAP',
                     'gaps': verdict['gaps'],
                     'subactivities': len(execution.get('subactivities') or [])})
    document = {'version': '1.0.0', 'criterion': 'CHK-02', 'result': 'EXECUTED',
                'executed': len(rows), 'passed': sum(row['result'] == 'PASS' for row in rows),
                'rows': rows, 'formal_closure': False, 'reviewer_authenticated': False,
                'writes_ledger': False}
    reference = _write(root, 'audit/chk-evidence/CHK-02.json', document)
    return {'reference': reference, 'executed': document['executed'], 'passed': document['passed']}


def _winners(ledger):
    """The record whose fields survive the population merge."""
    chosen = {entry['id']: entry for entry in ledger.get('entries') or []}
    plans = [entry['completion_plan'] for entry in ledger.get('entries') or []
             if (entry.get('completion_plan') or {}).get('items')]
    if plans:
        for item in plans[-1]['items']:
            chosen[item['id']] = item
    return chosen


def _criterion_evidence(holder, criterion_id):
    criteria = (holder.get('formal_closure_check') or {}).get('criteria') or []
    row = next((item for item in criteria if item.get('id') == criterion_id), None)
    evidence = (row or {}).get('evidence') or []
    return list(evidence) if isinstance(evidence, list) else []


def _criterion_status(holder, criterion_id):
    criteria = (holder.get('formal_closure_check') or {}).get('criteria') or []
    row = next((item for item in criteria if item.get('id') == criterion_id), None)
    return (row or {}).get('status') or 'PENDENTE'


def _subactivity_status(criterion_status):
    if criterion_status == 'APROVADO':
        return 'CONCLUIDO'
    if criterion_status == 'PARCIAL':
        return 'PARCIAL'
    return 'PENDENTE'


def ensure_criterion_subactivities(root):
    """Give every execution one subactivity per CHK, preserving rows already recorded."""
    from tools.efx.delivery_matrix import CRITERIA, REQUIRED
    root = Path(root)
    ledger = json.loads((root / LEDGER).read_text(encoding='utf-8'))
    winners = _winners(ledger)
    holders = {entry['id']: entry for entry in _chk01_holders(ledger)}
    created = []
    for execution_id in sorted(winners):
        record = winners[execution_id]
        holder = holders.get(execution_id, record)
        rows = record.setdefault('subactivities', [])
        if not isinstance(rows, list):
            continue
        present = {row.get('id'): row for row in rows if isinstance(row, dict)}
        for criterion in CRITERIA:
            identifier = '%s-%s' % (execution_id, criterion)
            status = _subactivity_status(_criterion_status(holder, criterion))
            evidence = _criterion_evidence(holder, criterion) if status == 'CONCLUIDO' else []
            current = present.get(identifier)
            if current is None:
                rows.append({'id': identifier, 'status': status,
                             'activity': REQUIRED[criterion], 'criterion': criterion,
                             'source': 'criterion-template', 'evidence': evidence})
                created.append(identifier)
            elif status == 'CONCLUIDO' and not current.get('evidence') and evidence:
                current['evidence'] = evidence
                created.append(identifier)
    if created:
        (root / LEDGER).write_text(json.dumps(ledger, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return created


def close_chk02_when_matrix_exists(root):
    """Close CHK-02 only after the activity matrix is present. No other gate changes."""
    from tools.efx.chk_semantics import evaluate
    root = Path(root)
    ledger = json.loads((root / LEDGER).read_text(encoding='utf-8'))
    winners = _winners(ledger)
    rows = build(root)['executions']
    certificates = {row['id']: row['certificate'] for row in rows}
    executions = {row['id']: row for row in rows}
    snapshot = []
    closable = []
    for execution_id, execution in sorted(executions.items()):
        verdict = next(item for item in evaluate(execution, certificates, root) if item['criterion'] == 'CHK-02')
        snapshot.append({'execution': execution_id, 'result': 'PASS' if verdict['semantic_ok'] else 'GAP',
                         'gaps': verdict['gaps'],
                         'subactivities': [row['id'] for row in execution.get('subactivities') or []]})
        if verdict['semantic_ok']:
            closable.append(execution_id)
    document = {'version': '1.0.0', 'criterion': 'CHK-02', 'result': 'MATRIX_RECORDED',
                'rows': snapshot, 'formal_closure': False, 'reviewer_authenticated': False}
    reference = _write(root, 'audit/chk-evidence/CHK-02-matrix.json', document)
    closed = []
    holders = {entry['id']: entry for entry in _chk01_holders(ledger)}
    for execution_id in closable:
        entry = holders.get(execution_id)
        if entry is None:
            continue
        row = next(item for item in entry['formal_closure_check']['criteria'] if item.get('id') == 'CHK-02')
        if row.get('status') == 'APROVADO' and row.get('gate', {}).get('closed') is True:
            continue
        row['status'] = 'APROVADO'
        row['evidence'] = [reference]
        close_gate(entry, 'CHK-02', root)
        winner = winners.get(execution_id)
        for subactivity in (winner.get('subactivities') or []) if winner is not None else []:
            if subactivity.get('id') == '%s-CHK-02' % execution_id:
                subactivity['status'] = 'CONCLUIDO'
                subactivity['evidence'] = [reference]
        if entry.get('formal_closure_check', {}).get('certified') is True:
            raise ValueError('EXEC_CERTIFIED_BY_CHK02:' + execution_id)
        closed.append(execution_id)
    if closed:
        (root / LEDGER).write_text(json.dumps(ledger, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return {'closed': closed, 'reference': reference}


def execute_pending_with_matrix(root):
    """Run every open CHK and open subactivity through the delivery matrix. Nothing is approved."""
    from tools.efx.chk_semantics import evaluate
    root = Path(root)
    executions = build(root)['executions']
    certificates = {row['id']: row['certificate'] for row in executions}
    criteria_rows = []
    subactivity_rows = []
    for execution in executions:
        verdicts = {item['criterion']: item for item in evaluate(execution, certificates, root)}
        for criterion in execution['criteria']:
            if criterion.get('status') == 'APROVADO' and criterion.get('closed'):
                continue
            verdict = verdicts[criterion['id']]
            criteria_rows.append({'execution': execution['id'], 'criterion': criterion['id'],
                                  'status': criterion.get('status'), 'result': 'GAP',
                                  'verdict': verdict['verdict'], 'gaps': verdict['gaps']})
        for subactivity in execution['subactivities']:
            if subactivity.get('status') == 'CONCLUIDO':
                continue
            linkage = subactivity.get('chk_linkage') or {}
            subactivity_rows.append({'id': subactivity['id'], 'execution': execution['id'],
                                     'status': subactivity.get('status'), 'result': 'GAP',
                                     'linkage_status': linkage.get('status'), 'basis': linkage.get('basis'),
                                     'criteria': [item['id'] for item in linkage.get('criteria') or []]})
    document = {'version': '1.0.0', 'result': 'EXECUTED', 'source': 'delivery-matrix',
                'criteria': criteria_rows, 'subactivities': subactivity_rows,
                'criteria_executed': len(criteria_rows), 'subactivities_executed': len(subactivity_rows),
                'approved': 0, 'formal_closure': False, 'writes_ledger': False}
    reference = _write(root, 'audit/chk-evidence/pending-matrix.json', document)
    return {'reference': reference, 'criteria': len(criteria_rows), 'subactivities': len(subactivity_rows)}


def apply_missing_chk03(root):
    """Create CHK-03 evidence and close that gate only where the blobs match."""
    root = Path(root)
    ledger = json.loads((root / LEDGER).read_text(encoding='utf-8'))
    executions = {row['id']: row for row in build(root)['executions']}
    closed = []
    for entry in _targets(ledger):
        criteria = (entry.get('formal_closure_check') or {}).get('criteria') or []
        row = next((item for item in criteria if item.get('id') == 'CHK-03'), None)
        if row is None or row.get('status') == 'APROVADO':
            continue
        document = chk03_document(executions[entry['id']], root)
        if document is None:
            continue
        relative = f'audit/chk-evidence/{entry["id"]}-CHK-03.json'
        row['status'] = 'APROVADO'
        row['evidence'] = [_write(root, relative, document)]
        close_gate(entry, 'CHK-03', root)
        closed.append(entry['id'])
    if closed:
        (root / LEDGER).write_text(json.dumps(ledger, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return closed
