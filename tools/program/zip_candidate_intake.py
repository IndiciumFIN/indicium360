"""Reconcile supplied candidate package observations with the current Git tree.

Never executes ZIP members, promotes status, overwrites files or assigns identities.
A byte match/declared link is a reuse lead, not functional acceptance.
"""
import hashlib
import json
import re
import subprocess
from collections import Counter, defaultdict
from pathlib import PurePosixPath

INPUT = 'tools/program/zip_candidate_inputs.json'


def pinned_tree(root, commit):
    if not re.fullmatch('[0-9a-f]{40}', commit):
        raise ValueError('UNPINNED_CANDIDATE_RECONCILIATION')
    raw = subprocess.check_output(['git', '-C', str(root), 'ls-tree', '-rz', commit], timeout=30)
    result = {}
    for record in raw.split(b'\0'):
        if not record:
            continue
        meta, path = record.split(b'\t', 1)
        _, typ, sha = meta.decode('ascii').split()
        if typ == 'blob':
            result[path.decode('utf-8')] = sha
    return result


def classify(path, sha, kind, tree, by_blob, by_name):
    exact = sorted(by_blob.get(sha, ()))
    if kind.startswith('SHA_ONLY_CRITERIA:'):
        return 'REJECT_SHA_ONLY_CRITERION_CHECK', exact, []
    if kind.startswith('UNSAFE') or kind.startswith('UNREADABLE'):
        return 'REJECT_UNSAFE_OR_UNREADABLE', exact, []
    if kind == 'CACHE':
        return 'EXCLUDE_CACHE', exact, []
    if kind == 'NESTED_ARCHIVE':
        return 'EMBEDDED_REFERENCE', exact, []
    if exact:
        return 'ALREADY_PRESENT_BYTES', exact, []
    if kind == 'WORKFLOW_OR_CONFIG':
        return 'HOLD_FROZEN_WORKFLOW_OR_CONFIG', [], []
    normalized = re.sub(r'^(?:efx-candidate/|reference/|EFX_M02_CORR\d+/)', '', path)
    normalized = re.sub(r'^modules/', 'tools/m02/', normalized)
    suggestions = sorted({p for p in (path, normalized) if p in tree})
    if not suggestions:
        suggestions = sorted(by_name.get(PurePosixPath(path).name, ()))
    if kind == 'CODE':
        return ('HOLD_COMPARE_NO_OVERWRITE' if suggestions else 'HOLD_NEW_CODE_SEMANTICS'), [], suggestions
    return 'REFERENCE_ONLY_NOT_ACCEPTANCE', [], suggestions


def reconcile(source, tree, census, commit):
    if source['version'] != 1 or census['source_commit'] != commit:
        raise ValueError('ZIP_CANDIDATE_SOURCE_MISMATCH')
    by_blob, by_name = defaultdict(list), defaultdict(list)
    for path, sha in tree.items():
        by_blob[sha].append(path)
        by_name[PurePosixPath(path).name].append(path)
    package_index, packages, all_counts = {}, [], Counter()
    unique, rejected = set(), {}
    for package in source['packages']:
        name = package['name']
        if name in package_index:
            raise ValueError('DUPLICATE_PACKAGE:' + name)
        digest = package.get('source_sha256')
        if not isinstance(digest, str) or re.fullmatch(r'[0-9a-f]{64}', digest) is None:
            raise ValueError('INVALID_SOURCE_SHA256:' + name)
        raw_zip = package.get('bytes')
        if raw_zip is None:
            verified = False
        elif hashlib.sha256(raw_zip).hexdigest() != digest:
            raise ValueError('SOURCE_SHA256_MISMATCH:' + name)
        else:
            verified = True
        member_index = defaultdict(list)
        counts = Counter()
        occurrences = []

        def visit(rows, prefix=''):
            for row in rows:
                path, sha, size, kind = row[:4]
                qualified = prefix + path
                decision, exact, suggestions = classify(path, sha, kind, tree, by_blob, by_name)
                item = {'member': qualified, 'blob': sha, 'size': size, 'kind': kind,
                        'disposition': decision, 'present_paths': exact, 'possible_target_paths': suggestions}
                occurrences.append(item)
                member_index[qualified].append(item)
                counts[decision] += 1
                unique.add(sha)
                if decision == 'REJECT_SHA_ONLY_CRITERION_CHECK':
                    rejected[sha] = int(kind.split(':')[1])
                if len(row) == 5:
                    visit(row[4], qualified + '!/')
        visit(package['members'])
        package_index[name] = member_index
        all_counts.update(counts)
        packages.append({'name': name, 'source_sha256': digest,
                         'source_sha256_bytes_verified': verified,
                         'counts': dict(sorted(counts.items())), 'occurrences': occurrences})

    links = defaultdict(list)
    resolved_link_count = 0
    for identity, package, declared, kind, limitation in source['links']:
        index = package_index.get(package, {})
        parts = [s.strip() for s in declared.split(';') if s.strip()]
        matches = [m for p in parts for m in index.get(p, ())]
        resolved = bool(parts) and all(len(index.get(p, ())) == 1 for p in parts)
        resolved_link_count += resolved
        links[identity].append({'package': package, 'declared_member': declared, 'type': kind,
                                'limitation': limitation, 'all_paths_identified': resolved,
                                'matches': [{'member': m['member'], 'disposition': m['disposition'],
                                             'present_paths': m['present_paths'],
                                             'possible_target_paths': m['possible_target_paths']} for m in matches],
                                'functional_acceptance': False})

    records = census['records']
    executions = {r['origin_ref'][0]: r for r in records if r['kind'] == 'EXEC'}
    criteria = defaultdict(list)
    for r in records:
        if r['kind'] == 'EXEC_CRITERION':
            criteria[r['origin_ref'][0]].append(r)
    front_index = {f['id']: f for f in source['fronts']}
    by_front, activity_rows, seen = defaultdict(list), [], set()
    for a in source['activities']:
        key = (a['origin'], a['id'])
        if key in seen:
            raise ValueError('DUPLICATE_INPUT_ACTIVITY:' + repr(key))
        seen.add(key)
        refs = sorted(set(a['fronts']))
        if any(x not in front_index for x in refs):
            raise ValueError('UNKNOWN_SPREADSHEET_FRONT:' + a['id'])
        candidate = {**a, 'fronts': refs, 'zip_links': links.get(a['id'], []),
                     'disposition': ('EXISTING_EXECUTION_REUSE' if a['origin'] == 'EXEC' and a['id'] in executions
                                     else 'HOLD_SEMANTIC_EQUIVALENCE_AND_RESIDUAL'),
                     'new_exec_assigned': False, 'formal_closure': False}
        activity_rows.append(candidate)
        for f in refs:
            by_front[f].append(candidate)
    exec_packets = {}
    for eid, execution in sorted(executions.items()):
        exec_packets[eid] = {'source_commit': commit, 'execution': execution,
                             'criteria': criteria[eid], 'zip_links': links.get(eid, []),
                             'spreadsheet_fronts': sorted(f for f in by_front
                                                         if any(a['id'] == eid and a['origin'] == 'EXEC' for a in by_front[f])),
                             'next_action': 'REUSE_SCOPE_MATCHED_FUNCTIONAL_EVIDENCE_OR_EXECUTE_EXISTING_HANDLER',
                             'formal_closure': False, 'canonical_writeback': False}
    front_packets = {}
    for fid, front in sorted(front_index.items()):
        activities = by_front[fid]
        direct = sorted({a['id'] for a in activities if a['origin'] == 'EXEC' and a['id'] in executions})
        front_packets[fid] = {'source_commit': commit, 'front': front,
                              'activity_refs': [{'origin': a['origin'], 'id': a['id']} for a in activities],
                              'existing_exec_refs': direct, 'zip_packages': sorted({l['package'] for a in activities for l in a['zip_links']}),
                              'disposition': ('REVIEW_SCOPE_MATCHED_EXEC_RESULTS' if direct else 'HOLD_MAPPING_OR_NEW_SCOPE'),
                              'formal_closure': False, 'canonical_writeback': False}
    other = []
    for r in records:
        if r['kind'] in ('EXEC', 'EXEC_CRITERION'):
            continue
        refs = r['candidate_exec_refs']
        other.append({'kind': r['kind'], 'source': r['source'], 'origin_ref': r['origin_ref'],
                      'recorded_status': r['recorded_status'], 'candidate_exec_refs': refs,
                      'zip_packages': sorted({l['package'] for e in refs for l in links.get(e, ())}),
                      'disposition': 'HOLD_SCOPE_MATCHED_FUNCTIONAL_EVIDENCE' if refs else 'HOLD_EQUIVALENCE_OR_SOURCE',
                      'formal_closure': False})
    summary = {'source_commit': commit, 'input_baseline': source['source_baseline'],
               'source_spreadsheet': source['source_spreadsheet'],
               'packages_read': len(packages), 'missing_packages': source['missing_packages'],
               'member_occurrences': sum(all_counts.values()), 'unique_member_blobs': len(unique),
               'dispositions': dict(sorted(all_counts.items())),
               'rejected_sha_only_criteria': sum(rejected.values()),
               'matrix_links': sum(map(len, links.values())), 'matrix_links_identified': resolved_link_count,
               'fronts': len(front_packets), 'activities': len(activity_rows), 'executions': len(exec_packets),
               'criteria': sum(map(len, criteria.values())), 'other_census_records': len(other),
               'fronts_without_exec': sorted(f for f, p in front_packets.items() if not p['existing_exec_refs']),
               'fronts_without_activity': sorted(f for f, p in front_packets.items() if not p['activity_refs']),
               'scope': 'CANDIDATE_REUSE_AND_RESIDUAL_DISCOVERY',
               'source_zip_bytes_available_in_ci': False,
               'formal_closure': False, 'canonical_writeback': False}
    return summary, packages, activity_rows, exec_packets, front_packets, other


def generate(root, commit, census, save):
    raw = subprocess.check_output(['git', '-C', str(root), 'show', commit + ':' + INPUT], timeout=30)
    summary, packages, activities, executions, fronts, other = reconcile(json.loads(raw), pinned_tree(root, commit), census, commit)
    save('zip-candidate-summary.json', summary)
    save('zip-candidate-packages.json', {'source_commit': commit, 'packages': packages})
    save('zip-candidate-activities.json', {'source_commit': commit, 'activities': activities})
    save('zip-candidate-other-pending.json', {'source_commit': commit, 'records': other})
    for eid, packet in executions.items():
        if not re.fullmatch(r'EXEC-\d{6}', eid):
            raise ValueError('INVALID_EXEC_PACKET_ID')
        save('zip-candidate-' + eid + '.json', packet)
    for fid, packet in fronts.items():
        if not re.fullmatch(r'M01-R\d{2}', fid):
            raise ValueError('INVALID_FRONT_PACKET_ID')
        save('zip-candidate-' + fid + '.json', packet)
    return summary
