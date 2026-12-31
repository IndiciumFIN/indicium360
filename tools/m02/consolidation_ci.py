"""Read-only consolidation evidence. No merge, approval or deletion."""
import argparse
import hashlib
import json
import os
import subprocess
from pathlib import Path
from disposition import build, prove, files
from m02_run import operational_pin

def branch_scope(name):
    """Branch labels are a routing guard, never proof of artifact ownership."""
    if name in ('main', 'ChuchuBeleza', 'test/efx-pilots'):
        return 'PROTECTED'
    if name in ('indicium360', 'plano/indicium360-recuperacao'):
        return 'OTHER_PROJECT'
    if name == 'efx' or name.startswith(('auto/efx/', 'claude/efx-', 'plano/efx-')):
        return 'EFX_CANDIDATE'
    return 'HOLD_SCOPE'


def addition_scope(row):
    """Reuse the M02 occurrence verdict; never resurrect an archived blob."""
    scope = branch_scope(row['branch'])
    if scope in ('OTHER_PROJECT', 'HOLD_SCOPE'):
        return 'PRESERVE_OUTSIDE_AUTOMATIC_SCOPE'
    if row['classification'] == 'ARCHIVE':
        return 'RETAIN_IN_GIT_HISTORY'
    if row['classification'] == 'PRESERVE':
        return 'ALREADY_PRESENT'
    if row['classification'] == 'DUPLICATE':
        return 'HOLD_ALIAS_OR_MODE'
    if row['classification'] != 'INCORPORATE':
        return 'HOLD_DIVERGENT_CONTENT'
    if scope != 'EFX_CANDIDATE' or row['ownership'] != 'EFX_EXCLUSIVE':
        return 'HOLD_APPLICABILITY_OR_SHARED_CONTROL'
    return 'CANDIDATE_ADD_ONLY'


def branch_reference_paths(mirror, target_commit, name):
    """Literal references in executable/control source; not exhaustive dependency proof."""
    done = subprocess.run(['git', '-C', str(mirror), 'grep', '-l', '-z', '-F',
                           '-e', name, target_commit, '--', '.github/', 'tools/',
                           'validators/', 'governance/'], capture_output=True, timeout=120)
    if done.returncode not in (0, 1):
        raise ValueError('BRANCH_REFERENCE_SCAN_FAILED')
    prefix = (target_commit + ':').encode()
    paths = []
    for path in done.stdout.split(b'\0'):
        if not path:
            continue
        if not path.startswith(prefix):
            raise ValueError('UNPINNED_BRANCH_REFERENCE')
        value = path[len(prefix):].decode('utf-8', 'surrogateescape')
        # Synthetic regression fixtures do not constitute runtime ref consumers.
        if not Path(value).name.startswith('test_') and 'tests' not in Path(value).parts:
            paths.append(value)
    return sorted(set(paths))


def non_ancestral_plan(queue):
    """Classify branches that are not ancestors. Never merge or delete."""
    rows = []
    for row in queue:
        if row['ancestry_verified']:
            action = 'ALREADY_RETAINED'
        elif row['scope'] == 'EFX_CANDIDATE':
            action = 'PREPARE_OURS_RETENTION'
        else:
            action = 'DO_NOT_ABSORB'
        rows.append({'branch': row['branch'], 'source_commit': row['source_commit'],
            'target_commit': row['target_commit'], 'scope': row['scope'], 'action': action,
            'strategy': 'ours' if action == 'PREPARE_OURS_RETENTION' else None,
            'apply_authorized': False, 'deletion_authorized': False, 'formal_closure': False})
    if any(row['apply_authorized'] or row['deletion_authorized'] or row['formal_closure'] for row in rows):
        raise ValueError('NON_ANCESTRAL_AUTOMATION_OVERREACH')
    return {'non_ancestral': sum(row['action'] != 'ALREADY_RETAINED' for row in rows),
        'prepare_ours_retention': sum(row['action'] == 'PREPARE_OURS_RETENTION' for row in rows),
        'do_not_absorb': sum(row['action'] == 'DO_NOT_ABSORB' for row in rows),
        'merge_executed': False, 'canonical_mutation': False, 'rows': rows}


def retirement_queue(mirror, branches, target, rows, backup=None, history=None, plans=None):
    """Prove Git retention independently of deletion or functional certification."""
    from collections import Counter
    result = []
    by_history = {row['branch']: row for row in (history or [])}
    for name, commit in sorted(branches.items()):
        if name == target:
            continue
        current = [row for row in rows if row['branch'] == name]
        counts = Counter(row['classification'] for row in current)
        ancestor = subprocess.run(['git', '-C', str(mirror), 'merge-base',
            '--is-ancestor', commit, branches[target]], timeout=120).returncode
        if ancestor not in (0, 1):
            raise ValueError('ANCESTRY_CHECK_FAILED')
        scope = branch_scope(name)
        history_row = by_history.get(name)
        exclusive = len(history_row['source_only']) if history_row is not None else None
        if exclusive is not None and (exclusive == 0) != (ancestor == 0):
            raise ValueError('BRANCH_HISTORY_ANCESTRY_MISMATCH')
        restored = bool(backup and backup.get('status') == 'RESTORED_VISIBLE_BRANCHES'
                        and backup.get('branches', {}).get('refs/heads/' + name) == commit)
        source_plan = (plans or {}).get(name, [])
        external = [r['path_b64'] for r in source_plan
                    if r.get('source') and r['action'] == 'HOLD_EXTERNAL_OR_LINK']
        references = branch_reference_paths(mirror, branches[target], name)
        # An ancestor preserves every commit/tree/blob through the target history.
        # Historical versions are not missing live artifacts.
        retained = (ancestor == 0 and set(counts) <= {'PRESERVE', 'ARCHIVE', 'DUPLICATE'})
        holds = ['EXTERNAL_BACKUP_AND_METADATA_UNVERIFIED', 'EXPLICIT_AUTHORIZATION_REQUIRED',
                 'OPEN_PR_AND_BRANCH_PROTECTION_UNVERIFIED', 'LIVE_REF_RECHECK_REQUIRED']
        if scope != 'EFX_CANDIDATE':
            holds.append('PROTECTED_OR_OUTSIDE_EFX_SCOPE')
        if ancestor:
            holds.append('HISTORY_NOT_ABSORBED')
        if not retained:
            holds.append('NONEXACT_OR_UNRETAINED_OCCURRENCES')
        if not restored:
            holds.append('PINNED_BACKUP_RESTORE_UNVERIFIED')
        if external:
            holds.append('EXTERNAL_OBJECT_OR_LINK_REVIEW')
        if references:
            holds.append('CONTROL_REFERENCE_REVIEW')
        if scope in ('PROTECTED', 'OTHER_PROJECT', 'HOLD_SCOPE'):
            decision = 'PRESERVE_SCOPE'
        elif retained and restored and not external:
            decision = 'GIT_RETENTION_PROVEN_REVIEW_FIRST'
        else:
            decision = 'HOLD_RECONCILIATION'
        result.append({'branch': name, 'source_commit': commit,
            'target_commit': branches[target], 'scope': scope,
            'classification_counts': dict(sorted(counts.items())),
            'automatic_disposition_counts': dict(sorted(Counter(addition_scope(r) for r in current).items())),
            'exclusive_commits': exclusive, 'ancestry_verified': ancestor == 0,
            'git_history_retention_proven': retained, 'pinned_backup_restored': restored,
            'external_or_link_paths_b64': sorted(external), 'control_reference_paths': references,
            'holds': sorted(holds), 'priority': decision,
            'formal_closure': False, 'deletion_authorized': False})
    return result


def tree_identities(mirror, tree):
    raw = subprocess.check_output(['git','-C',str(mirror),'ls-tree','-r','-z',tree],timeout=120)
    result = set()
    for entry in raw.split(bytes([0])):
        if entry:
            meta,path = entry.split(bytes([9]),1)
            mode,kind,oid = meta.decode().split()
            result.add((path.decode('utf-8','surrogateescape'),oid))
    return result


def stage_reconciliation(register, observed):
    """Diagnostic only: never infer reusable approval from blob equality alone."""
    from collections import Counter, defaultdict
    stages = register['stages']
    by_path = defaultdict(list)
    for row in register['artifacts']:
        by_path[row['path']].append(row)
    counts = {stage: Counter() for stage in stages}
    rows = []
    for path, oid in sorted(observed):
        matches = [r for r in by_path[path] if r['blob_sha'] == oid]
        identity = ('DUPLICATE' if len(matches)>1 else 'EXACT' if matches else
                    'CHANGED' if by_path[path] else 'NEW')
        prior = matches[0] if len(matches)==1 else {}
        decisions = {}
        for stage in stages:
            previous = prior.get('stages', {}).get(stage)
            decision = ('OBSERVED_CANDIDATE' if stage == 'inventory' else
                        'HOLD_POLICY_CONTRACT_EVIDENCE' if identity == 'EXACT' else
                        'HOLD_IDENTITY_RECONCILIATION')
            decisions[stage] = {'previous':previous,'decision':decision,
                                'reuse_authorized':False}
            counts[stage][decision] += 1
        rows.append({'path':path,'blob_sha':oid,'identity':identity,'stages':decisions})
    return {'rows':rows,'stage_counts':{k:dict(v) for k,v in counts.items()},
            'identity_counts':dict(Counter(r['identity'] for r in rows)),
            'canonical_mutation':False,'formal_closure':False}


def consolidate_candidates(mirror, base, staged):
    """Combine verified additions only; conflicts never overwrite the base."""
    import base64, os, tempfile
    from collections import defaultdict
    from tree_inventory import inventory
    def entries(tree):
        result = {}
        raw = subprocess.check_output(['git','-C',str(mirror),'ls-tree','-r','-z',tree],timeout=120)
        for entry in raw.split(b'\0'):
            if entry:
                meta,path = entry.split(b'\t',1)
                mode,kind,oid = meta.decode().split()
                result[path] = (mode,oid)
        return result
    original = entries(base)
    proposed = defaultdict(list)
    for candidate in staged:
        actual = entries(candidate['tree'])
        if any(actual.get(p) != v for p,v in original.items()):
            raise ValueError('BASE_TREE_CHANGED')
        additions = {base64.b64decode(p,validate=True) for p in candidate['additions']}
        if set(actual)-set(original) != additions:
            raise ValueError('UNDECLARED_ADDITIONS')
        for p in additions:
            proposed[p].append((candidate['branch'],actual[p]))
    conflicts = {}
    all_paths = set(original)|set(proposed)
    # Every proper directory prefix is computed once.
    prefixes = {p[:i] for p in all_paths for i,b in enumerate(p) if b == 47}
    for p, claims in proposed.items():
        if len({v for _,v in claims}) != 1:
            conflicts[p] = 'DIVERGENT_ORIGINS'
        elif p in prefixes or any(p[:i] in all_paths for i,b in enumerate(p) if b == 47):
            conflicts[p] = 'PATH_COLLISION'
    accepted = {p:claims[0][1] for p,claims in proposed.items() if p not in conflicts}
    with tempfile.TemporaryDirectory() as tmp:
        env = dict(os.environ,GIT_INDEX_FILE=str(Path(tmp)/'index'))
        def run(*args,data=None):
            return subprocess.check_output(['git','-C',str(mirror),*args],env=env,input=data,timeout=120)
        run('read-tree',base)
        if accepted:
            payload = b''.join(mode.encode()+b' '+oid.encode()+bytes([9])+p+bytes([0])
                               for p,(mode,oid) in sorted(accepted.items()))
            run('update-index','-z','--index-info',data=payload)
        tree = run('write-tree').decode().strip()
    if entries(tree) != {**original,**accepted}:
        raise ValueError('CONSOLIDATED_TREE_MISMATCH')
    return {'base':base,'tree':tree,'accepted':[{'path_b64':base64.b64encode(p).decode(),
            'origins':sorted(b for b,_ in proposed[p])} for p in sorted(accepted)],
            'conflicts':[{'path_b64':base64.b64encode(p).decode(),'reason':reason,
            'origins':sorted(b for b,_ in proposed[p])} for p,reason in sorted(conflicts.items())],
            'base_preserved':True,'publication_authorized':False,'deletion_authorized':False}


def execute(source, output, target='claude/efx-m02'):
    source, output = Path(source), Path(output)
    report = json.loads((source / 'report.json').read_text())
    branches = report['branches']
    mirror = source / 'mirror.git'
    pinned = operational_pin(os.environ)
    if pinned is not None:
        target = 'ChuchuBeleza'
        if branches.get(target) != pinned or 'main' in branches:
            raise ValueError(f'OPERATIONAL_SNAPSHOT_MISMATCH: expected={pinned} observed={branches.get(target)}')
    base = branches[target]
    output.mkdir(parents=True, exist_ok=False)
    rows = build(mirror, branches, target=target)
    proof = prove(mirror, branches, rows)
    if not proof['complete']:
        raise ValueError('Incomplete occurrence reconciliation')
    def save(name, data):
        (output / name).write_text(json.dumps(data, sort_keys=True, ensure_ascii=True, indent=2) + '\n')
    save('disposition.json', rows)
    # Complete commit census from the same pinned mirror, not the capped API diff.
    history = []
    for name, commit in sorted(branches.items()):
        if name == target:
            continue
        raw = subprocess.check_output(
            ['git','-C',str(mirror),'rev-list','--left-right',base+'...'+commit],
            text=True, timeout=120)
        target_only, source_only = [], []
        for line in raw.splitlines():
            if line.startswith('<'):
                target_only.append(line[1:])
            elif line.startswith('>'):
                source_only.append(line[1:])
            else:
                raise ValueError('INVALID_HISTORY_RECORD')
        # Patch equivalence is a candidate hint, not semantic or merge proof.
        cherry = subprocess.check_output(
            ['git','-C',str(mirror),'cherry',base,commit], text=True, timeout=120)
        equivalent, unmatched = [], []
        for line in cherry.splitlines():
            sign, oid = line.split()
            if sign not in ('+','-'):
                raise ValueError('INVALID_PATCH_RECORD')
            (equivalent if sign == '-' else unmatched).append(oid)
        if not set(equivalent + unmatched).issubset(source_only):
            raise ValueError('PATCH_HISTORY_SCOPE_MISMATCH')
        history.append({'branch':name,'source_commit':commit,'target_commit':base,
                        'target_only':target_only,'source_only':source_only,
                        'patch_equivalent_candidates':equivalent,
                        'patch_unmatched_candidates':unmatched,
                        'unclassified_commits':sorted(set(source_only)-set(equivalent)-set(unmatched)),
                        'semantic_equivalence_verified':False,'deletion_authorized':False})
    save('branch-history-reconciliation.json', {
        'target':target,'target_commit':base,'branch_count':len(branches),
        'comparisons':history,'canonical_mutation':False,'formal_closure':False})
    save('coverage.json', proof)
    # Retirement uses the existing verified backup and exact selective plans.
    backup_raw = (source / 'g09-backup.json').read_bytes()
    if hashlib.sha256(backup_raw).hexdigest() != report['files']['g09-backup.json']:
        raise ValueError('BACKUP_REPORT_FINGERPRINT_MISMATCH')
    backup = json.loads(backup_raw)
    dispositions = {(row['branch'], row['path']): row for row in rows}
    if len(dispositions) != len(rows):
        raise ValueError('DUPLICATE_DISPOSITION_IDENTITY')
    # Reuse the existing selective planner, pinned to the same census.
    from selective_plan import propose, verify, stage_additions
    from collections import Counter
    plans = []
    staged = []
    plan_rows = {}
    for name, commit in sorted(branches.items()):
        if name == target:
            continue
        plan = propose(mirror, base, commit)
        if not verify(mirror, plan, base, commit):
            raise ValueError('NONDETERMINISTIC_SELECTIVE_PLAN')
        filename = hashlib.sha256(name.encode()).hexdigest() + '.plan.json'
        save(filename, plan)
        import base64
        plan_rows[name] = plan['rows']
        accepted_scope, excluded = set(), Counter()
        for row in plan['rows']:
            if row['action'] != 'CANDIDATE_ADD':
                continue
            path = base64.b64decode(row['path_b64'], validate=True).decode('utf-8', 'surrogateescape')
            prior = dispositions.get((name, path))
            if not prior or prior['blob_sha'] != row['source']['sha'] or prior['mode'] != row['source']['mode']:
                raise ValueError('SELECTIVE_PLAN_DISPOSITION_MISMATCH')
            verdict = addition_scope(prior)
            if verdict == 'CANDIDATE_ADD_ONLY':
                accepted_scope.add(row['path_b64'])
            else:
                excluded[verdict] += 1
        candidate = stage_additions(mirror, plan, base, commit, eligible_paths=accepted_scope)
        candidate['scope_excluded_counts'] = dict(sorted(excluded.items()))
        staged.append({'branch': name, **candidate})
        plans.append({'branch': name, 'source_commit': commit, 'target_commit': base,
                      'file': filename, 'plan_sha256': plan['sha256'],
                      'actions': dict(sorted(Counter(r['action'] for r in plan['rows']).items())),
                      'scope_excluded_counts': dict(sorted(excluded.items())),
                      'eligible_additions': len(accepted_scope), 'apply_authorized': False})
    retirement = retirement_queue(mirror, branches, target, rows, backup, history, plan_rows)
    save('retirement-queue.json', retirement)
    save('non-ancestral-plan.json', non_ancestral_plan(retirement))
    retirement_by_branch = {row['branch']: row for row in retirement}
    save('selective-plan-index.json', plans)
    # Prioritize existing selective plans without changing their authorization.
    history_by_branch = {row['branch']: row for row in history}
    queue = []
    for item in plans:
        name = item['branch']
        h = history_by_branch[name]
        decision = retirement_by_branch[name]['priority']
        priority = (0 if decision == 'GIT_RETENTION_PROVEN_REVIEW_FIRST' else
                    2 if decision == 'PRESERVE_SCOPE' else 1)
        queue.append({'branch':name,'priority':priority,'source_commit':item['source_commit'],
                      'target_commit':item['target_commit'],'plan_file':item['file'],
                      'plan_sha256':item['plan_sha256'],'actions':item['actions'],
                      'unmatched_patch_count':len(h['patch_unmatched_candidates']),
                      'unclassified_commit_count':len(h['unclassified_commits']),
                      'disposition':decision,
                      'apply_authorized':False})
    queue.sort(key=lambda row:(row['priority'],row['branch']))
    if len(queue) != len(branches)-1 or len({row['branch'] for row in queue}) != len(queue):
        raise ValueError('BRANCH_QUEUE_COVERAGE_MISMATCH')
    save('prioritized-absorption-queue.json', {
        'target_commit':base,'branch_count':len(branches),'queue':queue,
        'batches':[queue[i:i+3] for i in range(0,len(queue),3)],
        'canonical_mutation':False,'formal_closure':False})
    save('candidate-tree-index.json', staged)
    # Qualify modifications by exact common-ancestor identity. Never overwrite
    # the destination or authorize sensitive paths merely because Git is clean.
    import base64
    modification_queue = []
    for item in plans:
        plan = json.loads((output / item['file']).read_text())
        ancestor = subprocess.check_output(
            ['git','-C',str(mirror),'merge-base','--all',base,item['source_commit']],
            text=True,timeout=120).splitlines()
        ancestor_files = files(mirror,ancestor[0]) if len(ancestor)==1 else {}
        for row in plan['rows']:
            if row['action'] != 'REVIEW_CONFLICT':
                continue
            path = base64.b64decode(row['path_b64'],validate=True)
            prior_row = dispositions.get((item['branch'],path.decode('utf-8','surrogateescape')))
            if prior_row is None:
                raise ValueError('MISSING_MODIFICATION_DISPOSITION')
            prior = ancestor_files.get(path.decode('utf-8','surrogateescape'))
            a,b = row['target'],row['source']
            sensitive = path.startswith((b'.github/',b'tools/',b'validators/',b'registers/',b'planning/',b'audit/')) or path.lower().endswith((b'.py',b'.sh',b'.js',b'.sql',b'.xlsm',b'.xlsb'))
            unchanged = bool(prior and a and prior.get('sha')==a.get('sha') and prior.get('mode')==a.get('mode'))
            modification_queue.append({'branch':item['branch'],'path_b64':row['path_b64'],
                'ancestor_commits':ancestor,'target_blob':a.get('sha') if a else None,
                'source_blob':b.get('sha') if b else None,
                'target_unchanged_since_ancestor':unchanged,
                'status': ('HOLD_SCOPE_OR_HISTORY' if branch_scope(item['branch']) != 'EFX_CANDIDATE'
                           or prior_row['ownership'] != 'EFX_EXCLUSIVE' or prior_row['classification'] != 'HOLD'
                           else 'HOLD_SENSITIVE_PATH' if sensitive
                           else 'CANDIDATE_REPLACEMENT_REVIEW' if unchanged else 'HOLD_DIVERGENT_CONTENT'),
                'apply_authorized':False})
    save('modification-reconciliation.json',{'target_commit':base,
        'rows':modification_queue,'canonical_mutation':False,'formal_closure':False})
    consolidated = consolidate_candidates(mirror, base, staged)
    save('consolidated-tree.json', consolidated)
    # Materialize only unambiguous, non-executable documentation replacements
    # in an isolated index. Preserve all other identities exactly.
    import os, tempfile
    claims = {}
    for row in modification_queue:
        claims.setdefault(row['path_b64'], []).append(row)
    replacements = {}
    for key, candidates in sorted(claims.items()):
        path = base64.b64decode(key,validate=True)
        if not path.startswith(b'docs/') or not path.lower().endswith((b'.md',b'.txt')):
            continue
        if any(r['status'] != 'CANDIDATE_REPLACEMENT_REVIEW' for r in candidates):
            continue
        if len({r['source_blob'] for r in candidates}) != 1:
            continue
        replacements[path] = candidates[0]
    before = tree_identities(mirror,consolidated['tree'])
    expected = dict(before)
    with tempfile.TemporaryDirectory() as tmp:
        env = dict(os.environ,GIT_INDEX_FILE=str(Path(tmp)/'index'))
        def run(*args,data=None):
            return subprocess.check_output(['git','-C',str(mirror),*args],env=env,input=data,timeout=120)
        run('read-tree',consolidated['tree'])
        applied = []
        for path,row in sorted(replacements.items()):
            name = path.decode('utf-8','surrogateescape')
            if expected.get(name) != row['target_blob']:
                raise ValueError('REPLACEMENT_TARGET_IDENTITY_MISMATCH')
            entry = run('ls-tree','-z',consolidated['tree'],'--',name)
            if not entry.startswith(b'100644 blob '):
                continue
            run('update-index','-z','--index-info',data=b'100644 '+row['source_blob'].encode()+bytes([9])+path+bytes([0]))
            expected[name] = row['source_blob']
            applied.append(row)
        replacement_tree = run('write-tree').decode().strip()
    if tree_identities(mirror,replacement_tree) != set(expected.items()):
        raise ValueError('REPLACEMENT_TREE_MISMATCH')
    save('controlled-replacement-tree.json',{'base_tree':consolidated['tree'],
         'tree':replacement_tree,'applied':applied,'exact_identity_verified':True,
         'publication_authorized':False,'formal_closure':False})
    # Execute each prioritized batch against the pinned base, then verify the
    # global candidate. Batch ordering must never hide cross-batch conflicts.
    staged_by_branch = {item['branch']:item for item in staged}
    batch_results = []
    for offset in range(0,len(queue),3):
        names = [item['branch'] for item in queue[offset:offset+3]]
        candidate = consolidate_candidates(mirror,base,[staged_by_branch[n] for n in names])
        batch_results.append({'batch':offset//3+1,'branches':names,**candidate})
    ordered = consolidate_candidates(mirror,base,[staged_by_branch[item['branch']] for item in queue])
    if ordered != consolidated:
        raise ValueError('ORDER_DEPENDENT_CONSOLIDATION')
    scope_exclusions = Counter()
    for item in plans:
        scope_exclusions.update(item['scope_excluded_counts'])
    save('wave-01-batch-execution.json', {
        'target_commit':base,'batches':batch_results,'global_candidate_tree':ordered['tree'],
        'accepted_count':len(ordered['accepted']),'conflict_count':len(ordered['conflicts']),
        'scope_excluded_occurrences':sum(scope_exclusions.values()),
        'scope_exclusion_counts':dict(sorted(scope_exclusions.items())),
        'order_independence_verified':True,'publication_authorized':False,
        'formal_closure':False})
    # Existing register transaction owns canonical writes; emit only pinned evidence.
    register_paths = [
        'planning/p.m.master-plan.plan.json',
        'registers/work-status/r.w.artifact-work-status.register.json',
        'registers/r.r.register-reconciliation.register.json',
        'audit/au.r.control-reuse-assessment.report.json',
        'registers/execution/r.e.execution-ledger.register.json']
    original = files(mirror, base)
    pointers = []
    for path in register_paths:
        item = original.get(path)
        pointers.append({'path':path,'blob_sha':item['sha'] if item else None,
                         'status':'PINNED' if item else 'HOLD_MISSING_REGISTER'})
    # Match the register's declared composite identity, not path alone.
    from collections import Counter
    register_path = 'registers/work-status/r.w.artifact-work-status.register.json'
    register = json.loads(subprocess.check_output(
        ['git','-C',str(mirror),'show',base+':'+register_path],timeout=120))
    if register['identity_key'] != ['path','blob_sha']:
        raise ValueError('UNSUPPORTED_REGISTER_IDENTITY')
    registered = Counter((row['path'],row['blob_sha']) for row in register['artifacts'])
    # A candidate is a tree object, not a commit; preserve inventory's commit-only gate.
    observed = tree_identities(mirror, consolidated['tree'])
    save('artifact-stage-reconciliation.json', stage_reconciliation(register, observed))
    missing = sorted(observed-set(registered))
    absent = sorted(set(registered)-observed)
    duplicates = sorted(key for key,count in registered.items() if count>1)
    save('artifact-register-reconciliation.json', {
        'register_version':register['version'],'register_source_commit':register['source_commit'],
        'candidate_tree':consolidated['tree'],'registered_count':sum(registered.values()),
        'candidate_count':len(observed),'exact_matches':len(observed & set(registered)),
        'unregistered_candidates':[{'path':p,'blob_sha':s} for p,s in missing],
        'registered_not_in_candidate':[{'path':p,'blob_sha':s} for p,s in absent],
        'duplicate_identities':[{'path':p,'blob_sha':s} for p,s in duplicates],
        'scope_equivalence_verified':False,'canonical_mutation':False,
        'status':'HOLD_SCOPE_AND_STAGE_RECONCILIATION'})
    save('register-reconciliation-input.json', {
        'base':base,'candidate_tree':consolidated['tree'],
        'registers':pointers,'accepted_count':len(consolidated['accepted']),
        'conflict_count':len(consolidated['conflicts']),
        'status':'HOLD_CANONICAL_TRANSACTION_AND_ARTIFACT_MAPPING',
        'canonical_mutation':False,'formal_closure':False})
    diffs = []
    for name, sha in sorted(branches.items()):
        if name == target:
            continue
        # Raw NUL-delimited metadata, not source text or secrets.
        data = subprocess.check_output(['git', '-C', str(mirror), 'diff',
            '--raw', '--no-abbrev', '-z', '--no-renames', base, sha], timeout=120)
        filename = hashlib.sha256(name.encode()).hexdigest() + '.diff.raw'
        (output / filename).write_bytes(data)
        diffs.append({'branch': name, 'commit': sha, 'file': filename,
                      'sha256': hashlib.sha256(data).hexdigest()})
    save('report.json', {'target': target, 'target_commit': base,
        'branches': branches, 'diffs': diffs, 'status': 'HOLD_REVIEW',
        'coverage_is_not_loss_proof': True, 'publication_authorized': False,
        'deletion_authorized': False, 'formal_closure': False})
    manifest = {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                for p in sorted(output.iterdir()) if p.is_file()}
    save('manifest.json', manifest)
    for name, digest in manifest.items():
        if hashlib.sha256((output / name).read_bytes()).hexdigest() != digest:
            raise ValueError('Manifest mismatch')
    return manifest

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source')
    parser.add_argument('output')
    parser.add_argument('--target', default='claude/efx-m02')
    args = parser.parse_args()
    execute(args.source, args.output, args.target)
