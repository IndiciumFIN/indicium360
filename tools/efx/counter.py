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


def formal_population(ledger):
    """Read-only canonical obligation census; never rewrite historical plans."""
    plan = resolve_plan(ledger)
    population = {}
    for rows in (ledger['entries'], plan['items'] if plan else []):
        seen = set()
        for row in rows:
            eid = row['id']
            if eid in seen:
                raise ValueError('DUPLICATE_EXECUTION_ID')
            seen.add(eid)
            population[eid] = {**population.get(eid, {}), **row}
    active_ids = {r['id'] for r in plan['items']} if plan else set()
    pending = []
    for eid, row in sorted(population.items()):
        closure = row.get('formal_closure_check') or {}
        criteria = closure.get('criteria') or []
        ids = [c.get('id') for c in criteria]
        complete = (len(ids) == 13 and set(ids) == {f'CHK-{i:02}' for i in range(1, 14)}
                    and all(c.get('status') in ('APROVADO', 'NAO_APLICAVEL') for c in criteria)
                    and closure.get('status') == 'CONCLUIDO')
        if not complete:
            pending.append({'id': eid, 'in_active_plan': eid in active_ids,
                            'implementation_status': row.get('status'),
                            'formal_closure': False})
    return {'population': len(population), 'pending': pending,
            'outside_active_plan': [r['id'] for r in pending if not r['in_active_plan']],
            'legacy_identity_census_complete': False,
            'publication_authorized': False}


def legacy_obligations(repo):
    """Preserve original identities and criteria; path links are not equivalence."""
    # Read the pinned activity register from the same Git snapshot.
    path = 'registers/activity-registry.v0.4.0.json'
    raw = repo.git('show', 'HEAD:' + path)
    source = json.loads(raw)
    rows = source['activities']
    ids = [row['id'] for row in rows]
    if len(ids) != len(set(ids)):
        raise ValueError('DUPLICATE_LEGACY_ID')
    return {'source': path, 'version': source['version'],
            'source_sha256': __import__('hashlib').sha256(raw).hexdigest(),
            'activities': [{'original_id': row['id'], 'title': row.get('title'),
                            'status': row.get('status'), 'approval': row.get('approval'),
                            'criteria': row.get('closure_criteria', []),
                            'dependencies': row.get('closure_dependencies', []),
                            'artifact_refs': row.get('artifact_refs', []),
                            'canonical_id': None, 'disposition': 'HOLD_EQUIVALENCE'}
                           for row in rows],
            'complete': False, 'publication_authorized': False}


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
    obligations = formal_population(repo.ledger)
    try:
        obligations['legacy'] = legacy_obligations(repo)
    except (ValueError, KeyError, TypeError, OSError, subprocess.CalledProcessError) as exc:
        obligations['legacy'] = {'status': 'HOLD_SOURCE', 'error': str(exc)}
    if any('error' in row for row in transitions):
        return {'current': now, 'delta': delta, 'transitions': transitions, 'formal_obligations': obligations,
                'patch': [], 'status': 'HOLD_HISTORY_INVALID'}
    return {'current': now, 'delta': delta, 'transitions': transitions, 'formal_obligations': obligations,
            'patch': [] if not delta else [
                {'op': 'test', 'path': '/remaining', 'value': now['declared']},
                {'op': 'replace', 'path': '/remaining', 'value': now['open']}],
            'status': 'CONSISTENT' if not delta else 'CANDIDATE_CORRECTION'}
