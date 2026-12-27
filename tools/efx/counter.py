"""Automatic reconciliation of the declared versus computed open counter."""
import collections
import json
import subprocess

from tools.efx.executors import LEDGER, OPEN


def resolve_plan(ledger, reference=None):
    """Validate each population independently; historical overlaps are legitimate."""
    plans = [e['completion_plan'] for e in ledger['entries']
             if e.get('completion_plan', {}).get('items')]
    for plan in plans:
        ids = [r.get('id') for r in plan['items']]
        if any(not isinstance(i, str) or not i.strip() for i in ids):
            raise ValueError('INVALID_EXECUTION_ID')
        if len(ids) != len(set(ids)):
            raise ValueError('DUPLICATE_EXECUTION_ID')
        allowed = set(OPEN) | {'MERGED', 'CONCLUIDO'}
        if any(r.get('status') not in allowed for r in plan['items']):
            raise ValueError('UNKNOWN_EXECUTION_STATUS')
    if not plans:
        return None
    plan = plans[-1]
    if reference is not None:
        if reference.get('active_plan_selector') != 'latest entries[].completion_plan':
            raise ValueError('UNSUPPORTED_PLAN_SELECTOR')
        if reference.get('execution_ids') != [r['id'] for r in plan['items']]:
            raise ValueError('PLAN_REFERENCE_MISMATCH')
    return plan


def census(ledger, reference=None):
    plan = resolve_plan(ledger, reference)
    if plan is None:
        return None
    declared = plan.get('remaining')
    if type(declared) is not int or declared < 0:
        raise ValueError('INVALID_REMAINING_COUNTER')
    counts = collections.Counter(r['status'] for r in plan['items'])
    return {'declared': plan.get('remaining'), 'open': sum(counts[s] for s in OPEN),
            'items': len(plan['items']), 'merged': counts['MERGED']}


def history(repo):
    """Every committed ledger version where the difference changed."""
    rows, previous = [], (0, None)
    log = repo.git('log', '--reverse', '--first-parent', '--format=%H', '--', LEDGER).decode().split()
    for commit in log:
        try:
            ledger = json.loads(repo.git('show', commit + ':' + LEDGER))
        except (ValueError, subprocess.CalledProcessError, OSError):
            rows.append({'commit': commit, 'error': 'UNREADABLE_LEDGER'})
            continue
        try:
            plan = resolve_plan(ledger)
            if plan is None or 'remaining' not in plan:
                rows.append({'commit': commit, 'status': 'HISTORICAL_COUNTER_NOT_DECLARED'})
                continue
            now = census(ledger)
        except (ValueError, KeyError, TypeError) as exc:
            rows.append({'commit': commit, 'error': str(exc)})
            continue
        delta = now['declared'] - now['open']
        if delta != previous[0]:
            rows.append({'commit': commit, 'ledger_version': ledger.get('version'), 'delta': delta,
                         'delta_change': delta - previous[0], 'before': previous[1], 'after': now})
        previous = (delta, now)
    return rows


def reconcile(repo):
    now = census(repo.ledger)
    delta = now['declared'] - now['open']
    transitions = history(repo)
    if any('error' in row for row in transitions):
        return {'current': now, 'delta': delta, 'transitions': transitions,
                'patch': [], 'status': 'HOLD_HISTORY_INVALID'}
    return {'current': now, 'delta': delta, 'transitions': transitions,
            'patch': [] if not delta else [
                {'op': 'test', 'path': '/remaining', 'value': now['declared']},
                {'op': 'replace', 'path': '/remaining', 'value': now['open']}],
            'status': 'CONSISTENT' if not delta else 'CANDIDATE_CORRECTION'}
