"""Read-only reconciliation of every tracked artifact, historical identity and pilot deliverable.

An owner is accountable for the artifact lifecycle, not automatically its author.
A proposed ownership contract never approves a criterion or authorizes publication.
"""
import json
import subprocess
from collections import Counter, defaultdict
from pathlib import Path

CONTRACT = 'governance/g.artifact-execution-ownership.contract.json'
LEDGER = 'registers/execution/r.e.execution-ledger.register.json'
MASTER = 'planning/p.m.master-plan.plan.json'
ACTIVITY = 'registers/activity-registry.v0.4.0.json'
LINKAGE = 'registers/execution/r.e.activity-linkage.register.json'


def read(root, path):
    return json.loads((Path(root) / path).read_bytes())


def population(ledger):
    from tools.efx.counter import resolve_plan
    plan = resolve_plan(ledger)
    result = {}
    for row in ledger['entries'] + (plan['items'] if plan else []):
        result[row['id']] = {**result.get(row['id'], {}), **row}
    return result


def validate_owner(row, known, activities):
    owner = row.get('owner')
    ref = row.get('activity_ref')
    if owner not in known:
        return 'UNKNOWN_EXEC'
    if ref != owner and activities.get(ref) != owner:
        return 'INVALID_ACTIVITY_REF'
    if not row.get('reason') or any(ref not in known for ref in row.get('consumer_execs', [])):
        return 'INVALID_OWNERSHIP_BASIS'
    return None


def reconcile(tree, contract, ledger, master, activities, historical, previous_linkage):
    known = population(ledger)
    activity_owners = {row['id']: row.get('owner') for row in master['activities']}
    activity_owners.update({row['id']: row.get('owner') for row in previous_linkage['activities']
                            if row.get('owner') in known})
    declarations = defaultdict(list)
    for row in contract['artifacts']:
        declarations[row['path']].append(row)
    evidence = defaultdict(list)
    tracked = {row['path']: row['sha'] for row in tree if row['type'] == 'blob'}
    if len(tracked) != sum(row['type'] == 'blob' for row in tree):
        raise ValueError('DUPLICATE_GIT_ARTIFACT')
    for activity in previous_linkage['activities']:
        for path in activity['artifacts'] + activity.get('missing_artifacts', []):
            if activity.get('owner') in known:
                evidence[path].append({'activity': activity['id'], 'owner': activity['owner'],
                                       'official': bool(activity.get('official'))})

    def gate(owner):
        if owner not in known:
            return None
        criteria = known[owner].get('formal_closure_check', {}).get('criteria', [])
        return {'execution': owner, 'activity': known[owner].get('activity'),
                'criteria': [row['id'] for row in criteria],
                'missing_evidence': [row['id'] for row in criteria
                                     if row.get('status') != 'APROVADO' or not row.get('evidence')],
                'formal_closure': False, 'certified': False}

    rows, gaps = [], []
    for path, oid in sorted(tracked.items()):
        candidates = declarations.pop(path, [])
        declaration = candidates[0] if len(candidates) == 1 else {}
        owner = declaration.get('owner')
        reason = ('NO_DECLARED_OWNER' if not candidates else 'MULTIPLE_PRIMARY_OWNERS'
                  if len(candidates) != 1 else validate_owner(declaration, known, activity_owners))
        if not reason and any(ref['official'] and ref['owner'] != owner and
                              ref['owner'] not in declaration.get('consumer_execs', [])
                              for ref in evidence[path]):
            reason = 'DECLARED_OWNER_CONFLICT'
        consumers = sorted(({ref['owner'] for ref in evidence[path]} |
                            set(declaration.get('consumer_execs', []))) - {owner})
        row = {'path': path, 'blob_sha': oid, 'primary_exec': owner if not reason else None,
               'activity_ref': declaration.get('activity_ref') if not reason else None,
               'reason': declaration.get('reason'), 'existing_refs': evidence[path],
               'consumer_execs': consumers, 'gate': gate(owner) if not reason else None,
               'status': reason or 'CANDIDATE_OWNER_BOUND', 'formal_closure': False}
        rows.append(row)
        if reason:
            gaps.append({'path': path, 'reason': reason, 'review_exec': 'EXEC-000076',
                         'creates_execution': False, 'deduplication_required': True})
    stale = sorted(declarations)
    # Historical identities stay separate from current tracked blobs. Their current
    # owner is the accountable disposition/recovery EXEC, not an inferred original creator.
    historical_rows = []
    identities = set()
    for item in historical['rows']:
        identity = (item['path'], item['blob_sha'])
        if identity in identities:
            raise ValueError('DUPLICATE_HISTORICAL_IDENTITY')
        identities.add(identity)
        owner = contract['historical_disposition_owners'].get(item['disposition'])
        if owner not in known:
            raise ValueError('UNKNOWN_HISTORICAL_OWNER')
        historical_rows.append({**item, 'primary_exec': owner, 'activity_ref': owner,
                                'ownership_role': 'HISTORICAL_LIFECYCLE',
                                'original_execution': None, 'consumer_execs': ['EXEC-000065', 'EXEC-000069']
                                if owner != 'EXEC-000069' else ['EXEC-000065'],
                                'gate': gate(owner), 'formal_closure': False})
    # Each planned document relation is individually addressable; missing deliverables
    # are not treated as existing files or as certified pilot contracts.
    doc_rows, docs_seen = [], set()
    doc_specs = contract['deliverable_kinds']
    for pilot in master['pilots']:
        for doc in pilot.get('documentation', []):
            identifier = pilot['id'] + ':' + doc['id']
            if identifier in docs_seen:
                raise ValueError('DUPLICATE_PILOT_DELIVERABLE')
            docs_seen.add(identifier)
            spec = doc_specs.get(doc['kind'])
            if not spec or validate_owner(spec, known, activity_owners):
                raise ValueError('UNMAPPED_DELIVERABLE_KIND:' + doc['kind'])
            explicit = doc.get('artifact_refs') or []
            present = sorted(set(explicit) & set(tracked))
            doc_rows.append({'id': identifier, 'pilot': pilot['id'], 'kind': doc['kind'],
                             'primary_exec': spec['owner'], 'activity_ref': spec['activity_ref'],
                             'consumer_execs': spec.get('consumer_execs', []),
                             'source_status': doc.get('status'), 'artifact_refs': present,
                             'missing_refs': sorted(set(explicit) - set(tracked)),
                             'status': 'REVIEW_EXISTING_ARTIFACT' if present else 'HOLD_MATERIALIZATION',
                             'gate': gate(spec['owner']), 'formal_closure': False})
    # Preserve every activity reference and report missing links independently.
    activity_rows = []
    seen = set()
    tracked_by = {row['path']: row for row in rows}
    paths_by_activity, docs_by_activity = defaultdict(list), defaultdict(list)
    for row in rows:
        if row['activity_ref']:
            paths_by_activity[row['activity_ref']].append(row['path'])
    for row in doc_rows:
        docs_by_activity[row['activity_ref']].append(row['id'])
    for activity in activities['activities']:
        key = activity['id']
        if key in seen:
            raise ValueError('DUPLICATE_ACTIVITY')
        seen.add(key)
        refs = activity.get('artifact_refs') or []
        owner = activity_owners.get(key)
        owned_refs = sorted(paths_by_activity[key])
        existing = sorted(set(refs) & set(tracked))
        activity_rows.append({'activity': key, 'owner': owner,
                              'artifacts': sorted(set(existing) | set(owned_refs)),
                              'declared_artifacts': existing, 'candidate_owned_artifacts': owned_refs,
                              'planned_deliverables': sorted(docs_by_activity[key]),
                              'closure_gate': gate(owner),
                              'missing_refs': sorted(set(refs) - set(tracked)),
                              'owner_linked': sorted(path for path in set(refs) & set(tracked)
                                                     if tracked_by[path]['primary_exec']),
                              'formal_closure': False})
    by_exec = Counter(row['primary_exec'] for row in rows if row['primary_exec'])
    counts = {'tracked': len(rows), 'candidate_owned': sum(by_exec.values()), 'unowned': len(gaps),
              'stale_declarations': len(stale), 'historical': len(historical_rows),
              'historical_owned': len(historical_rows), 'deliverables': len(doc_rows),
              'deliverables_with_candidate_owner': len(doc_rows),
              'deliverables_without_artifact': sum(not row['artifact_refs'] for row in doc_rows),
              'activities': len(activity_rows), 'activities_without_artifacts': sum(not row['artifacts'] for row in activity_rows)}
    return {'status': 'HOLD_MAPPING' if gaps or stale else 'CANDIDATE_MAPPING_COMPLETE',
            'counts': counts, 'artifacts': rows, 'historical_artifacts': historical_rows,
            'deliverables': doc_rows, 'activities': activity_rows, 'owner_counts': dict(sorted(by_exec.items())),
            'new_activity_review': gaps, 'stale_declarations': stale,
            'certificate': {'status': 'NOT_ISSUED', 'reason': 'Ownership is not functional acceptance; CI, criteria, independent audit and authorized approval remain required.'},
            'certified': False, 'formal_closure': False, 'canonical_writeback': False}


def build(root):
    from tools.efx.inventory_sync import git_rows
    from tools.efx.historical_scope import census
    root = Path(root)
    rows = git_rows(root)
    contract = read(root, CONTRACT)
    ledger = read(root, LEDGER)
    # Individual EXEC PR evidence already declares its owner. Accept only exact schema,
    # matching path, and a valid Ledger ID; arbitrary new files still block.
    declared = {row['path'] for row in contract['artifacts']}
    known = population(ledger)
    for row in rows:
        path = row['path']
        if row['type'] != 'blob' or path in declared or not path.startswith('audit/executions/') or not path.endswith('.json'):
            continue
        evidence = read(root, path)
        owner = evidence.get('exec')
        if (owner in known and path == 'audit/executions/' + owner + '.json'
                and evidence.get('formal_closure_authorized') is False and evidence.get('publication_authorized') is False):
            contract['artifacts'].append({'path': path, 'owner': owner, 'activity_ref': owner,
                                          'reason': 'Explicit EXEC in individual evidence record; publication disabled.',
                                          'consumer_execs': []})
    document = reconcile(rows, contract, ledger, read(root, MASTER),
                         read(root, ACTIVITY), census(root), read(root, LINKAGE))
    work = read(root, 'registers/work-status/r.w.artifact-work-status.register.json')
    current = {row['path'] for row in rows if row['type'] == 'blob'}
    retired = {(row['path'], row['blob_sha']): row for row in work.get('retired_operational_artifacts', [])}
    for row in work['artifacts']:
        if row['path'] not in current:
            retired[(row['path'], row['blob_sha'])] = row
    document['retired_operational_artifacts'] = [
        {'path': key[0], 'blob_sha': key[1], 'primary_exec': 'EXEC-000072',
         'activity_ref': 'EXEC-000072', 'status': 'HOLD_RETENTION_REVIEW', 'formal_closure': False,
         'deletion_authorized': False} for key in sorted(retired)]
    document['counts']['retired_operational'] = len(retired)
    head = subprocess.check_output(['git', '-C', str(root), 'rev-parse', 'HEAD'], text=True).strip()
    independent = set(filter(None, subprocess.check_output(['git', '-C', str(root), 'ls-files', '-z'])
                             .decode('utf-8', 'surrogateescape').split('\0')))
    document['source_commit'] = head
    document['audit'] = {'git_index_matches_tree': independent == {row['path'] for row in rows if row['type'] == 'blob'},
                         'source_commit': head, 'certificate_issued': False}
    if not document['audit']['git_index_matches_tree']:
        document['status'] = 'HOLD_TREE_MISMATCH'
    return document
