"""Qualify CHK-09 from one completed CI run. A running run is rejected."""
import json
import re
from pathlib import Path

from tools.efx.chk_gates import close_gate
from tools.efx.delivery_matrix import build

JOB_TOKEN = re.compile(r'(JOB_\d+)')
LEDGER = 'registers/execution/r.e.execution-ledger.register.json'


def _job(token, jobs):
    matched = [job for job in jobs if (token + '-') in job['name']]
    if len(matched) != 1:
        return None, 'JOB_NOT_IN_RUN:' + token
    if matched[0]['conclusion'] != 'success':
        return None, 'JOB_NOT_SUCCESS:' + matched[0]['name']
    return matched[0]['name'], None


def qualify(executions, run):
    """Return one row per execution. Nothing here writes the ledger."""
    if run.get('status') != 'completed' or run.get('conclusion') != 'success':
        raise ValueError('CI_NOT_COMPLETE')
    if not run.get('run_id') or not re.fullmatch(r'[0-9a-f]{40}', str(run.get('head_sha') or '')):
        raise ValueError('CI_NOT_AUTHENTICATED')
    if not str(run.get('workflow') or '').startswith('.github/workflows/'):
        raise ValueError('CI_NOT_AUTHENTICATED')
    jobs = run.get('jobs') or []
    if not jobs or any(not job.get('name') or not job.get('conclusion') for job in jobs):
        raise ValueError('CI_NOT_AUTHENTICATED')
    rows = []
    for execution in executions:
        gaps = []
        covered = []
        steps = execution.get('ci_steps') or []
        if not steps:
            gaps.append('NO_DIRECT_CI_STEP')
        for step in steps:
            if step.get('workflow') != run['workflow']:
                gaps.append('WORKFLOW_NOT_IN_RUN:' + str(step.get('workflow') or ''))
                continue
            token = JOB_TOKEN.match(str(step.get('step') or ''))
            if token is None:
                gaps.append('JOB_NOT_IN_RUN:' + str(step.get('step') or ''))
                continue
            name, gap = _job(token.group(1), jobs)
            if gap:
                gaps.append(gap)
            else:
                covered.append(name)
        rows.append({'execution': execution['id'], 'criterion': 'CHK-09',
                     'result': 'GAP' if gaps else 'QUALIFIED', 'gaps': sorted(set(gaps)),
                     'jobs': sorted(set(covered)), 'steps': len(steps), 'sha': run['head_sha']})
    if len({row['execution'] for row in rows}) != len(rows):
        raise ValueError('CI_POPULATION_MISMATCH')
    return {'version': '1.0.0', 'criterion': 'CHK-09', 'run_id': run['run_id'],
            'head_sha': run['head_sha'], 'workflow': run['workflow'],
            'status': 'completed', 'conclusion': 'success', 'jobs': jobs, 'rows': rows,
            'qualified': sum(row['result'] == 'QUALIFIED' for row in rows),
            'formal_closure': False, 'reviewer_authenticated': False, 'writes_ledger': False}


def _holders(ledger):
    chosen = {}

    def consider(node):
        if not isinstance(node, dict) or not str(node.get('id', '')).startswith('EXEC-'):
            return
        check = node.get('formal_closure_check')
        if isinstance(check, dict) and any(item.get('id') == 'CHK-09' for item in check.get('criteria') or []):
            chosen[node['id']] = node

    for entry in ledger.get('entries') or []:
        consider(entry)
        for item in (entry.get('completion_plan') or {}).get('items') or []:
            consider(item)
    return chosen


def write_qualification(root, run):
    root = Path(root)
    document = qualify(build(root)['executions'], run)
    relative = 'audit/chk-evidence/CHK-09.json'
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(document, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    import hashlib
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    return 'file:%s#sha256:%s' % (relative, digest), document


def close_qualified_chk09(root, run):
    """Close CHK-09 only where every declared step succeeded in this completed run."""
    root = Path(root)
    reference, document = write_qualification(root, run)
    qualified = {row['execution'] for row in document['rows'] if row['result'] == 'QUALIFIED'}
    ledger = json.loads((root / LEDGER).read_text(encoding='utf-8'))
    closed = []
    for execution_id, entry in sorted(_holders(ledger).items()):
        if execution_id not in qualified:
            continue
        row = next(item for item in entry['formal_closure_check']['criteria'] if item.get('id') == 'CHK-09')
        if row.get('status') == 'APROVADO' and (row.get('gate') or {}).get('closed') is True:
            continue
        row['status'] = 'APROVADO'
        row['evidence'] = [reference]
        close_gate(entry, 'CHK-09', root)
        if entry.get('formal_closure_check', {}).get('certified') is True:
            raise ValueError('EXEC_CERTIFIED_BY_CHK09:' + execution_id)
        closed.append(execution_id)
    if closed:
        (root / LEDGER).write_text(json.dumps(ledger, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return {'reference': reference, 'qualified': sorted(qualified), 'closed': closed}
