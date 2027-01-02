"""Read-only delivery report for EXEC-000090, EXEC-000091, EXEC-000092,
EXEC-000093, EXEC-000094, EXEC-000095 and EXEC-000096.
A reference is an impact candidate, never a grant of ownership or acceptance.
"""
from collections import Counter, defaultdict
import json
from graphlib import TopologicalSorter

from tools.efx import auditor, counter
from tools.efx.delivery_matrix import REGISTER, TEST
from tools.efx.executors import WORK, OPEN
from tools.efx.qualification import POINTERS, RULES, counters_match
from tools.execution.orchestrator import downstream_impact


def ordered(items):
    graph = {r['id']: tuple(sorted(r.get('dependencies') or [])) for r in items}
    if len(graph) != len(items):
        raise ValueError('DUPLICATE_EXEC')
    for eid, deps in graph.items():
        if set(deps) - graph.keys() or len(set(deps)) != len(deps):
            raise ValueError('INVALID_DEPENDENCY:' + eid)
    return list(TopologicalSorter(dict(sorted(graph.items()))).static_order())


def changes(repo, head):
    parents = repo.git('rev-list', '--parents', '-n', '1', head).decode().split()[1:]
    if not parents:
        return None, {p: ('A', None) for p in repo.tree()}
    base = parents[0]
    tokens = iter(repo.git('diff', '--name-status', '-z', '-M', base, head, '--')
                  .decode('utf-8', 'surrogateescape').rstrip('\0').split('\0'))
    rows = {}
    for status in tokens:
        if status:
            old = next(tokens) if status.startswith('R') else None
            rows[next(tokens)] = (status, old)
    return base, rows


def identities(records):
    owners = defaultdict(set)
    counts = Counter()
    for r in records:
        path = r['path']
        counts[path] += 1
        owners[path].add(path)
        for alias in r.get('aliases') or []:
            if not isinstance(alias, str) or not alias or alias == path:
                raise ValueError('INVALID_ALIAS:' + path)
            owners[alias].add(path)
    conflicts = sorted(k for k in owners if len(owners[k]) != 1 or counts[k] > 1)
    return {k: sorted(v) for k, v in owners.items()}, conflicts


def kind(path):
    if path.startswith('.github/workflows/') and path.endswith(('.yaml', '.yml')):
        return 'workflow'
    if TEST.search(path) or path.endswith(('_test.py', '.test.js', '.spec.js')):
        return 'test'
    if path.endswith(('.py', '.sh', '.ps1', '.rb', '.js', '.ts', '.mjs')):
        return 'script'
    return 'artifact'


def links(matrix):
    refs = defaultdict(set)
    for eid, r in matrix.items():
        refs['audit/executions/' + eid + '.json'].add(eid)
        for p in r['code'] + r['tests'] + [s['workflow'] for s in r['ci_steps']]:
            refs[p].add(eid)
        rule = RULES.get(int(eid.split('-')[-1]))
        if rule:
            refs[rule[1]].add(eid)
            for test in rule[3:]:
                refs[test.rsplit('.', 2)[0].replace('.', '/') + '.py'].add(eid)
    return refs


OWNERSHIP = 'registers/execution/r.e.file-ownership.register.json'

# These registers record each other's blob, so a write can only cite the version it replaced.
MUTUAL = ('MAIN-INVENTORY.json', 'registers/pilot-registry.v0.2.0.json', WORK)


def declared_owners(document, paths, known):
    """Primary owners decided by a person. Fails closed on any row that cannot be checked."""
    owners = {}
    for row in document['files']:
        path, owner = row['path'], row['owner']
        if path in owners or path not in paths or owner not in known:
            raise ValueError('INVALID_OWNERSHIP:' + path)
        owners[path] = owner
    return owners


def reconcile_ownership(document, tree, matrix, activities, refs):
    """Separate explicit decisions, downstream consumers and unapproved suggestions."""
    known = set(matrix)
    accepted = declared_owners(document, tree, known)
    by_path = {row['path']: row for row in document['files']}
    result = {}
    for path in sorted(tree):
        row = by_path.get(path, {})
        owner = accepted.get(path)
        activity = row.get('activity_ref')
        consumers = row.get('consumer_execs', [])
        if owner and (not row.get('reason') or not activity or
                      (activity != owner and activities.get(activity) != owner)):
            raise ValueError('INVALID_ACTIVITY:' + path)
        if (not isinstance(consumers, list) or set(consumers) - known or
                len(consumers) != len(set(consumers)) or owner in consumers):
            raise ValueError('INVALID_CONSUMER:' + path)
        candidates = set(refs.get(path, ())) & known
        if not owner:
            # Exact sibling for a new test, or the associated dossier.
            from pathlib import PurePosixPath
            f = PurePosixPath(path)
            if f.name.startswith('test_'):
                sibling = str(f.with_name(f.name[5:]))
                if sibling in accepted:
                    candidates.add(accepted[sibling])
            if f.parent.as_posix() == 'audit/executions' and f.stem in known:
                candidates.add(f.stem)
        result[path] = dict(primary=owner, activity=activity, consumers=sorted(consumers),
                            reason=row.get('reason'), classification=kind(path),
                            state='DECLARED' if owner else 'HOLD_REVIEW',
                            suggestions=[] if owner else sorted(candidates))
    return result


def ownership_for(repo, matrix):
    def collect():
        document = repo.json(OWNERSHIP) if OWNERSHIP in repo.tree() else {'files': []}
        activities = {a['id']: a.get('owner') for a in repo.json(POINTERS[0])['activities']}
        allocation = reconcile_ownership(document, repo.tree(), matrix, activities, links(matrix))
        from tools.efx.delivery_matrix import LINKAGE
        for entry in repo.json(LINKAGE)['activities']:
            if not entry.get('official'):
                continue
            for path in entry['artifacts']:
                record = allocation.get(path)
                if record and record['primary'] and entry['owner'] not in [record['primary'], *record['consumers']]:
                    raise ValueError('OFFICIAL_OWNER_CONFLICT:' + path)
        return allocation
    return repo.memo('ownership_by_path', collect)


def one_write_behind(repo, head, records):
    """Mutual registers whose recorded blob is exactly the one their last write replaced."""
    recorded = {r['path']: r.get('blob_sha') for r in records}
    behind = set()
    for path in MUTUAL:
        last = repo.git('log', '-1', '--format=%H', head, '--', path).decode().strip()
        if not last:
            continue
        previous = repo.git('ls-tree', last + '^', '--', path).decode().split()
        if previous and recorded.get(path) == previous[2]:
            behind.add(path)
    return behind


def inventory(tree, records, delta, refs, known, behind=frozenset()):
    owners, conflicts = identities(records)
    registered = {r['path']: r for r in records}
    rows, seeds, unresolved = [], set(), []
    for path in sorted(set(tree) | set(delta) | set(registered)):
        mode, oid = tree.get(path, (None, None))
        status, old = delta.get(path, (None, None))
        targets = owners.get(path, [])
        ids = set(refs.get(path, ())) | set(refs.get(old, ()))
        for target in targets:
            ids.update(refs.get(target, ()))
        if ids - known:
            raise ValueError('UNRESOLVED_EXEC:' + path)
        gaps = []
        if not oid:
            gaps.append('ABSENT')
        if path in conflicts or old in conflicts:
            gaps.append('IDENTITY_CONFLICT')
        if old and owners.get(old) != [path]:
            gaps.append('RENAME_UNRECONCILED')
        if path not in registered:
            gaps.append('NOT_REGISTERED')
        elif oid and registered[path].get('blob_sha') != oid and path not in behind:
            gaps.append('STALE_BLOB')
        if not ids:
            gaps.append('NO_EXEC_REFERENCE')
        if status:
            seeds.update(ids)
            if not ids or any(g in gaps for g in ('IDENTITY_CONFLICT', 'RENAME_UNRECONCILED')):
                unresolved.append(path)
        rows.append(dict(path=path, blob=oid, mode=mode, kind=kind(path), change=status,
                         previous=old, identities=targets, references=sorted(ids), gaps=gaps))
    return rows, sorted(seeds), unresolved, conflicts


def review(results, expected):
    if set(results) != set(expected):
        raise ValueError('EXECUTOR_POPULATION')
    for eid, result in results.items():
        checks = result['checks']
        valid = 'CHECKS_PASSED_NOT_CLOSED' if checks and all(c['ok'] is True for c in checks) else 'HOLD_CHECKS'
        if (result['id'] != eid or not checks or result['status'] != valid
                or len({c['name'] for c in checks}) != len(checks)
                or any(type(c['ok']) is not bool or not c['name'] or 'observed' not in c for c in checks)
                or any(r.get(k) for r in [result] + checks for k in
                       ('formal_closure', 'canonical_writeback', 'publication_authorized'))
                or auditor.review(checks)['problems']):
            raise ValueError('EXECUTOR_CONTRACT:' + eid)
    return sorted(k for k, r in results.items() if r['status'] == 'HOLD_CHECKS')


def observed(repo, head):
    def scan():
        matrix = {r['id']: r for r in repo.json(REGISTER)['executions']}
        base, delta = changes(repo, head)
        refs = links(matrix)
        if base and REGISTER in repo.tree(base):
            previous = json.loads(repo.git('show', base + ':' + REGISTER))
            old = links({r['id']: r for r in previous['executions']})
            for path, (_, prior) in delta.items():
                for key in (path, prior):
                    refs[path].update(old.get(key, set()).intersection(matrix))
        for path, row in ownership_for(repo, matrix).items():
            if row['primary']:
                refs[path].add(row['primary'])
                refs[path].update(row['consumers'])
        records = repo.json(WORK)['artifacts']
        rows = inventory(repo.tree(), records, delta, refs, set(matrix),
                         one_write_behind(repo, head, records))
        return (matrix, base, delta, *rows)
    return repo.memo(('delivery', head), scan)


def supplement(repo, head, eid):
    from tools.efx.executors import check
    n = int(eid.split('-')[-1])
    if n not in (71, 90, 92, 93, 94, 95):
        return []
    matrix, base, delta, files, direct, unknown, collisions = observed(repo, head)
    if n == 71:
        missing = [p for p, item in ownership_for(repo, matrix).items() if not item['primary']]
        return [check('every_file_has_declared_owner', not missing, missing)]
    if n == 90:
        tracked = {f['path']: (f['mode'], f['blob']) for f in files if f['blob']}
        return [check('observed_tree_matches', tracked == repo.tree(), len(tracked))]
    if n == 92:
        missing = [f['path'] for f in files if 'RENAME_UNRECONCILED' in f['gaps']]
        return [check('identity_no_collision', not collisions, collisions),
                check('changed_aliases_resolve', not missing, missing)]
    if n == 93:
        unknown = sorted(set(unknown) | {p for p, item in ownership_for(repo, matrix).items()
                                         if p in delta and not item['primary']})
        return [check('changed_references_complete', not unknown, unknown)]
    if n == 94:
        counts = Counter(f['kind'] for f in files if f['blob'])
        return [check('discovered_scripts_tests_workflows',
                      all(counts[k] for k in ('script','test','workflow')), dict(counts))]
    graph = {k: r['dependencies'] for k, r in matrix.items()}
    reached = downstream_impact(graph, direct)
    return [check('diff_impact_expanded', set(direct) <= set(reached) <= set(matrix),
                  dict(base=base, direct=direct, affected=reached, unresolved=len(unknown)))]


def build(repo, head, results, qualification, transaction):
    matrix, base, delta, files, direct, unknown, collisions = observed(repo, head)
    allocation = ownership_for(repo, matrix)
    for f in files:
        f['ownership'] = allocation.get(f['path'])
    unknown = sorted(set(unknown) | {p for p, item in allocation.items()
                                     if p in delta and not item['primary']})
    plan = repo.plan['items']
    held = review(results, [r['id'] for r in plan if r['status'] in OPEN])
    graph = {eid: r['dependencies'] for eid, r in matrix.items()}
    affected = downstream_impact(graph, direct)
    pointers = [repo.json(POINTERS[0])['active_execution_plan'],
                repo.json(POINTERS[1])['checkpoint']['active_execution_plan'],
                repo.json(POINTERS[2])['active_plan_reconciliation']]
    census = counter.census(repo.ledger)
    counts = Counter(r['status'] for r in plan)
    aligned = counters_match(pointers, repo.ledger['version'], counts, census['declared'], len(results))
    aligned = aligned and all(Counter(p.get('execution_ids', [])) == Counter(r['id'] for r in plan)
                              for p in pointers)
    if transaction['canonical_mutation']:
        raise ValueError('UNEXPECTED_WRITE')
    by_exec = defaultdict(list)
    for f in files:
        if f['change']:
            for eid in f['references']:
                by_exec[eid].append(f['path'])
    criteria = defaultdict(list)
    for c in qualification['criteria']:
        criteria[c['execution']].append({k: c[k] for k in
            ('criterion', 'recorded', 'proposed_status', 'qualification', 'residual')})
    deliveries = {}
    for eid, r in sorted(matrix.items()):
        checks = results.get(eid, {}).get('checks', [])
        deliveries[eid] = dict(activity=r['activity'], recorded=r['status'],
            implementation=r['code'], tests=r['tests'], steps=r['ci_steps'],
            changed=by_exec[eid], dependencies=graph[eid],
            waiting=[d for d in graph[eid] if d not in matrix or matrix[d]['status'] not in ('MERGED','CONCLUIDO')],
            impact='DIRECT' if eid in direct else 'TRANSITIVE' if eid in affected else 'NOT_IDENTIFIED',
            execution=results.get(eid, {}).get('status', 'NOT_RUN'),
            passed=[c['name'] for c in checks if c['ok']],
            failed=[c['name'] for c in checks if not c['ok']],
            qualified=qualification['qualified'].get(eid, []), criteria=criteria[eid],
            gaps=r['gaps'], closed=sum(c['closed'] for c in r['criteria']))
    summary = dict(declared_owners=sum(bool(r['primary']) for r in allocation.values()),
        pending_owners=sum(not r['primary'] for r in allocation.values()), tracked=len(repo.tree()), changes=len(delta), direct=len(direct),
        transitive=len(set(affected)-set(direct)), unresolved_changes=len(unknown),
        identity_conflicts=len(collisions), registers_aligned=aligned,
        transaction=transaction['status'], checked=len(results), held=len(held),
        passed=len(results)-len(held), recorded=dict(Counter(c['recorded'] for c in qualification['criteria'])),
        proposed=dict(Counter(c['proposed_status'] for c in qualification['criteria'])),
        closed=sum(r['closed'] for r in deliveries.values()),
        kinds=dict(Counter(f['kind'] for f in files if f['blob'])),
        gaps=dict(Counter(g for f in files for g in f['gaps'])))
    return dict(source_commit=head, base=base, summary=summary, counter=census,
                register_version=repo.ledger['version'], candidate_files=transaction['files'],
                order=ordered(plan), direct=direct, affected=affected, unresolved=unknown,
                collisions=collisions, files=files, deliveries=deliveries, held=held,
                formal_closure=False, canonical_writeback=False, publication_authorized=False)
