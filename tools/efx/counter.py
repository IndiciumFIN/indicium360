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


def mapping_census(ledger, master, linkage, handoff):
    """Count reviews independently from the executable queue. Never allocate IDs."""
    plan = master['active_execution_plan']
    current = census(ledger, plan)
    known = set(plan['execution_ids'])
    queue = master['mapping_review']
    owner = next(x['owner'] for x in master['activities'] if x['id'] == 'M01-R14')
    if owner != queue['requirement_review_owner'] or owner not in known:
        raise ValueError('INVALID_REVIEW_OWNER')
    refs = set()
    counts = collections.Counter()
    holds = set()
    for item in queue['items']:
        ref = item['source_ref']
        expected = 'HOLD_MAPPING' if ref.startswith('AUT-') else 'REVIEW_SCOPE'
        if (not ref.startswith(('AUT-', 'SYNC-')) or ref in refs or item['official'] is not False
                or item['status'] != expected or item['review_ref'] not in known
                or not set(item['support_refs']) <= known):
            raise ValueError('INVALID_MAPPING_REVIEW:' + ref)
        refs.add(ref)
        counts[expected] += 1
        if expected == 'HOLD_MAPPING':
            holds.add(ref)
    if dict(counts) != queue['counts']:
        raise ValueError('STALE_MAPPING_COUNTER')
    source = {line.split('|')[1].strip() for line in handoff.splitlines()
              if line.startswith('| AUT-') and line.rstrip('| ').endswith('HOLD_MAPPING')}
    rows = [b for b in linkage['bindings'] if b['kind'] == 'AUT_REQUIREMENT']
    pending = [b for b in rows if b['disposition'] == 'HOLD_MAPPING']
    routed = {b['id'] for b in rows if b['id'] in source and b['disposition'] == 'RECONCILED'
              and b['link_basis'] == 'SCOPE_RECONCILED' and b['owner'] in known}
    if (holds != source - routed or holds != {b['id'] for b in pending}
            or len(holds) != len(pending) or linkage['counts']['hold_mapping'] != len(holds)
            or any(b['official'] or b['gate'] or b['owner'] != owner for b in pending)):
        raise ValueError('MAPPING_POPULATION_MISMATCH')
    return {'open_executions': current['open'], 'handoff_holds': len(source),
            'scope_routed': sorted(routed), 'hold_mapping': len(holds),
            'review_scope': counts['REVIEW_SCOPE'], 'proposal_count': len(refs)}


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
                    and all((c.get('status') == 'APROVADO' and c.get('evidence'))
                            or (c.get('status') == 'NAO_APLICAVEL' and str(c.get('justification') or '').strip())
                            for c in criteria)
                    and closure.get('status') == 'CONCLUIDO')
        if not complete:
            pending.append({'id': eid, 'in_active_plan': eid in active_ids,
                            'implementation_status': row.get('status'),
                            'formal_closure': False})
    return {'population': len(population), 'pending': pending,
            'outside_active_plan': [r['id'] for r in pending if not r['in_active_plan']],
            'legacy_identity_census_complete': False,
            'publication_authorized': False}



def expanded_formal_plan(ledger, plan):
    """Candidate scope extension, separate from the executable completion_plan.

    Historic and merged identities retain their own criteria. Review references
    identify an existing workstream, never criterion equivalence or approval.
    """
    active = resolve_plan(ledger)
    if active is None or plan.get('items') != active['items']:
        raise ValueError('ACTIVE_PLAN_SOURCE_MISMATCH')
    obligations = formal_population(ledger)
    pending = {r['id'] for r in obligations['pending']}
    active_rows = {r['id']: r for r in active['items']}
    original_rows = {r['id']: r for r in ledger['entries']}
    population = {eid: {**original_rows.get(eid, {}), **active_rows.get(eid, {})}
                  for eid in sorted(set(original_rows) | set(active_rows))}
    historical_routes = collections.defaultdict(set)
    for owner in active_rows:
        if active_rows[owner]['status'] not in OPEN:
            continue
        source = population[owner]
        history_rows = source.get('historical_reconciliation')
        if isinstance(history_rows, list):
            for row in history_rows:
                if row.get('id') in original_rows:
                    historical_routes[row['id']].add(owner)
        prior = source.get('prior_ci')
        if isinstance(prior, dict) and prior.get('execution_id') in original_rows:
            historical_routes[prior['execution_id']].add(owner)
    rows = []
    for eid, source in population.items():
        criteria = (source.get('formal_closure_check') or {}).get('criteria') or []
        state = source.get('status')
        refs = []
        if eid in active_rows and state in OPEN:
            lane = 'EXECUTION_QUEUE'
        elif eid not in pending:
            lane = 'RECORDED_CLOSURE_REVIEW'
        elif eid not in active_rows:
            lane = 'HISTORICAL_REVIEW'
            refs = sorted(historical_routes[eid] - {eid})
        elif state == 'MERGED':
            lane = 'MERGED_REVIEW'
            successor = (source.get('merger') or {}).get('successor')
            if (successor in active_rows and successor != eid
                    and active_rows[successor]['status'] in OPEN
                    and eid in active_rows[successor].get('merged_from', [])):
                refs = [successor]
        else:
            lane = 'OTHER_FORMAL_REVIEW'
        rows.append({'id': eid, 'lane': lane, 'implementation_status': state,
                     'formal_pending': eid in pending,
                     'criterion_count': len(criteria),
                     'review_refs': refs,
                     'review_disposition': ('HOLD_SCOPE_CONFIRMATION' if refs else
                         'HOLD_ROUTE_REQUIRED' if lane in ('HISTORICAL_REVIEW', 'MERGED_REVIEW', 'OTHER_FORMAL_REVIEW')
                         else 'NO_ROUTE_ASSIGNED')})
    result = {'schema_version': 1, 'ledger_version': ledger['version'],
              'items': rows, 'execution_ids': [r['id'] for r in rows],
              'pending_formal_ids': sorted(pending),
              'counts': dict(sorted(collections.Counter(r['lane'] for r in rows).items())),
              'criterion_count': sum(r['criterion_count'] for r in rows),
              'publication_authorized': False, 'formal_closure_inferred': False,
              'legacy_identity_scope': 'HOLD_SEPARATE_RECONCILIATION'}
    validate_expanded_formal_plan(result)
    return result


def validate_expanded_formal_plan(value):
    """Validate the exact derived projection; replay also checks source equality."""
    import re
    def invalid():
        raise ValueError('INVALID_FORMAL_PLAN')
    if not isinstance(value, dict) or set(value) != {
        'schema_version', 'ledger_version', 'items', 'execution_ids',
        'pending_formal_ids', 'counts', 'criterion_count', 'publication_authorized',
        'formal_closure_inferred', 'legacy_identity_scope'
    }:
        invalid()
    if (type(value['schema_version']) is not int or value['schema_version'] != 1
            or not isinstance(value['ledger_version'], str)
            or value['publication_authorized'] is not False
            or value['formal_closure_inferred'] is not False
            or value['legacy_identity_scope'] != 'HOLD_SEPARATE_RECONCILIATION'):
        invalid()
    rows = value['items']
    if not isinstance(rows, list):
        invalid()
    lanes = {'EXECUTION_QUEUE', 'HISTORICAL_REVIEW', 'MERGED_REVIEW',
             'OTHER_FORMAL_REVIEW', 'RECORDED_CLOSURE_REVIEW'}
    ids = []
    for row in rows:
        if not isinstance(row, dict) or set(row) != {
            'id', 'lane', 'implementation_status', 'formal_pending',
            'criterion_count', 'review_refs', 'review_disposition'
        }:
            invalid()
        if (not isinstance(row['id'], str) or not re.fullmatch(r'EXEC-[0-9]{6}', row['id'])
                or row['lane'] not in lanes
                or not isinstance(row['implementation_status'], str)
                or type(row['formal_pending']) is not bool
                or type(row['criterion_count']) is not int or row['criterion_count'] < 0
                or not isinstance(row['review_refs'], list)
                or any(not isinstance(r, str) for r in row['review_refs'])):
            invalid()
        if row['lane'] == 'EXECUTION_QUEUE' and row['implementation_status'] not in OPEN:
            invalid()
        if row['lane'] == 'MERGED_REVIEW' and row['implementation_status'] != 'MERGED':
            invalid()
        if row['lane'] in ('HISTORICAL_REVIEW', 'MERGED_REVIEW', 'OTHER_FORMAL_REVIEW'):
            if not row['formal_pending'] or row['review_disposition'] != (
                    'HOLD_SCOPE_CONFIRMATION' if row['review_refs'] else 'HOLD_ROUTE_REQUIRED'):
                invalid()
        elif row['review_refs'] or row['review_disposition'] != 'NO_ROUTE_ASSIGNED':
            invalid()
        if row['lane'] == 'RECORDED_CLOSURE_REVIEW' and row['formal_pending']:
            invalid()
        ids.append(row['id'])
    queue = {r['id'] for r in rows if r['lane'] == 'EXECUTION_QUEUE'}
    if (ids != sorted(set(ids)) or ids != value['execution_ids']
            or value['pending_formal_ids'] != [r['id'] for r in rows if r['formal_pending']]
            or value['counts'] != dict(collections.Counter(r['lane'] for r in rows))
            or type(value['criterion_count']) is not int
            or value['criterion_count'] != sum(r['criterion_count'] for r in rows)):
        invalid()
    for row in rows:
        refs = row['review_refs']
        if refs != sorted(set(refs)) or row['id'] in refs or not set(refs) <= queue:
            invalid()
    return value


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
    if repo.git('rev-parse', '--is-shallow-repository').decode().strip() == 'true':
        return [{'error': 'SHALLOW_HISTORY'}]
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
                'origin': None, 'patch': [], 'status': 'HOLD_HISTORY_INVALID'}
    if not delta:
        prior = next((row for row in reversed(transitions)
                      if row.get('delta') not in (None, 0) and 'after' in row), None)
        explained = None if prior is None else {
            'commit': prior['commit'], 'ledger_version': prior.get('ledger_version'),
            'declared': prior['after']['declared'], 'open': prior['after']['open'],
            'delta': prior['delta'], 'applied': True,
            'canonical_disposition': 'HISTORICAL_COUNTER_RECONCILED'}
        return {'current': now, 'delta': delta, 'transitions': transitions, 'formal_obligations': obligations,
                'origin': explained, 'patch': [], 'status': 'CONSISTENT'}
    origin = next((row for row in transitions if row.get('delta') == delta and 'after' in row), None)
    explained = None if origin is None else {
        'commit': origin['commit'], 'ledger_version': origin.get('ledger_version'),
        'declared': origin['after']['declared'], 'open': origin['after']['open'],
        'delta': delta, 'applied': False,
        'canonical_disposition': 'HISTORICAL_COUNTER_PRESERVED_ORIGIN_UNRESOLVED'}
    return {'current': now, 'delta': delta, 'transitions': transitions, 'formal_obligations': obligations,
            'origin': explained,
            'patch': [] if not delta else [
                {'op': 'test', 'path': '/remaining', 'value': now['declared']},
                {'op': 'replace', 'path': '/remaining', 'value': now['open']}],
            'status': 'CONSISTENT' if not delta else 'CANDIDATE_CORRECTION'}
