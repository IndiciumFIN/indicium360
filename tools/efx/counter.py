"""Automatic reconciliation of the declared versus computed open counter."""
import collections
import json

from tools.efx.executors import LEDGER, OPEN


def census(ledger):
    plans = [e['completion_plan'] for e in ledger['entries'] if e.get('completion_plan', {}).get('items')]
    if not plans:
        return None
    plan = plans[-1]
    # EXEC-000073: reject malformed active populations before deriving counts.
    ids = [r.get('id') for r in plan['items']]
    if any(not isinstance(i, str) or not i.strip() for i in ids):
        raise ValueError('INVALID_EXECUTION_ID')
    if len(ids) != len(set(ids)):
        raise ValueError('DUPLICATE_EXECUTION_ID')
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
        except ValueError:
            rows.append({'commit': commit, 'error': 'UNREADABLE_LEDGER'})
            continue
        now = census(ledger)
        if now is None or now['declared'] is None:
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
    return {'current': now, 'delta': delta, 'transitions': history(repo),
            'patch': [] if not delta else [
                {'op': 'test', 'path': '/remaining', 'value': now['declared']},
                {'op': 'replace', 'path': '/remaining', 'value': now['open']}],
            'status': 'CONSISTENT' if not delta else 'CANDIDATE_CORRECTION'}
