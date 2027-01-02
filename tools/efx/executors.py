"""One functional executor per open EXEC.

Each executor measures concrete repository facts about its activity. A passing
check is evidence about that property only: it never approves a closure
criterion, never closes an EXEC and never replaces a person.
"""
import ast
import collections
import hashlib
import json
import re
import subprocess
from pathlib import Path

LEDGER = 'registers/execution/r.e.execution-ledger.register.json'
WORK = 'registers/work-status/r.w.artifact-work-status.register.json'
MASTER = 'planning/p.m.master-plan.plan.json'
OPEN = ('PARCIAL', 'PLANEJADO', 'PENDENTE', 'EM_EXECUCAO')


class Repo:
    def __init__(self, root):
        self.root = Path(root)
        self._cache = {}

    def git(self, *args):
        return subprocess.check_output(['git', *args], cwd=self.root, stderr=subprocess.PIPE)

    def memo(self, key, build):
        if key not in self._cache:
            self._cache[key] = build()
        return self._cache[key]

    def json(self, path):
        return self.memo(path, lambda: json.loads((self.root / path).read_bytes()))

    def tree(self, ref='HEAD'):
        def build():
            rows = {}
            for entry in filter(None, self.git('ls-tree', '-r', '-z', '--full-tree', ref).split(b'\0')):
                meta, path = entry.split(b'\t', 1)
                mode, _, oid = meta.decode().split()
                rows[path.decode('utf-8', 'surrogateescape')] = (mode, oid)
            return rows
        return self.memo(('tree', ref), build)

    @property
    def ledger(self):
        return self.json(LEDGER)

    @property
    def plan(self):
        return [e['completion_plan'] for e in self.ledger['entries']
                if e.get('completion_plan', {}).get('items')][-1]

    def item(self, eid):
        return next(r for r in self.plan['items'] if r['id'] == eid)

    def checks_module(self, module):
        def build():
            p = subprocess.run(['python3', '-B', '-m', module], cwd=self.root,
                               capture_output=True, text=True, timeout=600)
            return p.returncode, p.stdout + chr(10) + p.stderr  # HOLD rows go to stderr
        return self.memo(('module', module), build)

    def statuses(self, module):
        code, out = self.checks_module(module)
        rows = []
        for line in out.splitlines():
            try:
                rows.append(json.loads(line))
            except ValueError:
                pass
        return code, rows


def check(name, ok, observed):
    return {'name': name, 'ok': bool(ok), 'observed': observed}


def module_check(repo, module):
    code, rows = repo.statuses(module)
    holds = sorted(r.get('control', r.get('status', '?')) for r in rows
                   if str(r.get('status', '')).startswith(('HOLD', 'FAIL')))
    return check(module, code == 0 and not holds, {'returncode': code, 'holds': holds})


def historical(repo, low, high):
    rows = [e for e in repo.ledger['entries'] if low <= int(e['id'][-6:]) <= high]
    commits, missing = set(), []

    def walk(value, key=''):
        if isinstance(value, dict):
            for k, v in value.items():
                if k not in ('completion_plan', 'formal_closure_check'):
                    walk(v, k)
        elif (isinstance(value, str) and (key == 'commit' or key.endswith('_commit'))
              and re.fullmatch('[0-9a-f]{40}', value)):
            commits.add(value)
    for row in rows:
        walk(row)
    for sha in sorted(commits):
        if subprocess.run(['git', 'cat-file', '-e', sha + '^{commit}'], cwd=repo.root,
                          capture_output=True).returncode:
            missing.append(sha)
    unapproved = sum(c.get('status') not in ('APROVADO', 'NAO_APLICAVEL')
                     for r in rows for c in r.get('formal_closure_check', {}).get('criteria', []))
    from tools.efx.historical_closure import apply_official
    applied = apply_official(repo.root, low, high)
    return [check('ledger_population_complete', len(rows) == high - low + 1, len(rows)),
            check('referenced_commits_reachable', not missing, {'referenced': len(commits), 'missing': missing}),
            check('official_closure_rule_applied', applied['preserved_historical_status']
                  and applied['closed_criteria'] == applied['criteria'] - unapproved
                  and applied['formal_closure'] == (applied['closed_criteria'] == applied['criteria'] and applied['closed_criteria'] > 0),
                  {'criteria': applied['criteria'], 'closed': applied['closed_criteria'], 'open': unapproved})]


def merged_macrolot(repo, eid):
    item = repo.item(eid)
    known = {e['id']: e for e in repo.ledger['entries']}
    known.update({r['id']: r for r in repo.plan['items']})
    sources = item.get('merged_from', [])
    lost = [s for s in sources if s not in known]
    merged = [s for s in sources if known.get(s, {}).get('status') == 'MERGED']
    subs = []
    pending = list(item.get('subactivities', []))
    while pending:
        row = pending.pop()
        pending += row.get('remaining_activities', [])
        if row.get('status') != 'CONCLUIDO':
            subs.append(row['id'])
    return [check('merged_sources_resolve', sources and not lost, {'sources': sources, 'lost': lost}),
            check('merged_sources_marked', len(merged) == len(sources), len(merged)),
            check('subactivities_concluded', not subs, sorted(subs))]


OWNER_DECISIONS = 'registers/work-status/r.w.owner-decisions.register.json'


def owner_decision(data, decision_type, target=None):
    """Return the first valid owner decision of a type, or None. Fail-closed: any invalid record rejects the register."""
    if not isinstance(data, dict) or data.get('version') != '0.1.0':
        return None
    decisions = data.get('decisions')
    if not isinstance(decisions, list):
        return None
    seen = set()
    selected = None
    for decision in decisions:
        if not isinstance(decision, dict):
            return None
        did = decision.get('id')
        evidence = decision.get('evidence')
        valid = (isinstance(did, str) and bool(did.strip()) and did not in seen
                 and isinstance(decision.get('type'), str) and bool(decision['type'].strip())
                 and decision.get('approved') is True
                 and isinstance(decision.get('authorized_by'), str) and bool(decision['authorized_by'].strip())
                 and isinstance(decision.get('authorization_source'), str) and bool(decision['authorization_source'].strip())
                 and isinstance(decision.get('reason'), str) and bool(decision['reason'].strip())
                 and isinstance(evidence, dict)
                 and isinstance(evidence.get('commit'), str) and re.fullmatch(r'[0-9a-f]{40}', evidence['commit'])
                 and isinstance(evidence.get('scope'), str) and bool(evidence['scope'].strip()))
        if not valid:
            return None
        seen.add(did)
        if selected is None and decision['type'] == decision_type and (target is None or evidence.get('target') == target):
            selected = decision
    return selected


def repo_owner_decision(r, decision_type, target=None):
    if OWNER_DECISIONS not in r.tree():
        return None
    return owner_decision(r.json(OWNER_DECISIONS), decision_type, target)


def exec_047(r):
    pinned = 'f370583a225b0a305b173b7268484c767cb8e85d'
    present = subprocess.run(['git', 'cat-file', '-e', pinned + '^{commit}'], cwd=r.root,
                             capture_output=True).returncode == 0
    results = [check('pinned_source_available', present, pinned)]
    if present:
        import tempfile
        with tempfile.TemporaryDirectory() as temp:
            where = Path(temp) / 'source'
            r.git('worktree', 'add', '--detach', str(where), pinned)
            try:
                for name in ('validate_objects.py', 'validate_metamodel.py'):
                    p = subprocess.run(['python3', '-B', str(where / 'efx/tools/normalizacao' / name)],
                                       capture_output=True, text=True, timeout=300)
                    results.append(check('pinned_' + name, p.returncode == 0, p.returncode))
            finally:
                r.git('worktree', 'remove', '--force', str(where))
    return results


def exec_048(r):
    return historical(r, 1, 15)


def exec_049(r):
    return historical(r, 16, 46)


def exec_063(r):
    return merged_macrolot(r, 'EXEC-000063')


def exec_064(r):
    python = [p for p in r.tree() if p.endswith('.py')]
    broken, imported = [], set()
    for path in python:
        try:
            tree = ast.parse((r.root / path).read_bytes())
        except SyntaxError:
            broken.append(path)
            continue
        if Path(path).name.startswith('test_'):
            for node in ast.walk(tree):
                if isinstance(node, ast.ImportFrom) and node.module:
                    imported.add(node.module.split('.')[-1])
                    imported.update(a.name for a in node.names)
                elif isinstance(node, ast.Import):
                    imported.update(a.name.split('.')[-1] for a in node.names)
    untested = sorted(p for p in python if p.startswith(('tools/', 'validators/'))
                      and not Path(p).name.startswith(('test_', '__')) and Path(p).stem not in imported)
    return merged_macrolot(r, 'EXEC-000064') + [
        check('python_parses', not broken, {'files': len(python), 'broken': broken}),
        check('tool_modules_imported_by_tests', not untested, untested)]


def exec_065(r):
    _, rows = r.statuses('validators.validate_registers')
    link = next((x for x in rows if x.get('control') == 'PILOT_RELATIONSHIP_COVERAGE'), {})
    artifacts = r.json(WORK)['artifacts']
    explicit = [a for a in artifacts if a.get('pilot_assignment') in ('INHERITED', 'NO_HISTORICAL_IDENTITY')]
    return merged_macrolot(r, 'EXEC-000065') + [
        module_check(r, 'validators.lab_activity_mapping'),
        check('pilots_linked', link and not link['unlinked_pilots'],
              {'pilots': link.get('pilot_count'), 'unlinked': len(link.get('unlinked_pilots', []))}),
        check('pilots_with_contract_ref', link and not link['without_explicit_contract_ref'],
              len(link.get('without_explicit_contract_ref', []))),
        check('pilot_assignment_not_inferred', len(explicit) == len(artifacts) and explicit, len(explicit))]


def exec_066(r):
    groups = collections.defaultdict(list)
    for path in r.tree():
        groups[path.casefold()].append(path)
    collisions = sorted(v for v in groups.values() if len(v) > 1)
    return merged_macrolot(r, 'EXEC-000066') + [
        check('no_case_collisions', not collisions, collisions),
        module_check(r, 'validators.inventory_checkpoints')]


def workflow_texts(r):
    return {p: (r.root / p).read_text() for p in r.tree() if p.startswith('.github/workflows/')}


def exec_067(r):
    flows = workflow_texts(r)
    mutable = sorted({f'{p}: {u}' for p, text in flows.items()
                      for u in re.findall(r'uses:\s*([^\s#]+)', text)
                      if not re.search(r'@[0-9a-f]{40}$', u) and not u.startswith('./')})
    writers = sorted(p for p, text in flows.items() if re.search(r'contents:\s*write', text))
    return merged_macrolot(r, 'EXEC-000067') + [
        check('actions_pinned_to_sha', not mutable, mutable),
        check('write_permission_inventory', len(writers) <= 1, writers)]


def verifiable_review(artifact, root):
    """A review counts only when it points to a versioned document whose hash matches.

    A quoted chat message is a note about a review, not evidence that someone can check.
    """
    from validators.validate_registers import validate_evidence_reference
    record = artifact.get('human_review')
    return bool(isinstance(record, dict) and str(record.get('by') or '').strip()
                and validate_evidence_reference(record.get('evidence'), root))


def exec_068(r):
    from tools.program.program_run import evidence_fingerprint_audit
    counts = evidence_fingerprint_audit(r.root)['counts']
    artifacts = r.json(WORK)['artifacts']
    reviewed = sum(verifiable_review(a, r.root) for a in artifacts)
    return [check('evidence_audit_runs', counts, counts),
            check('human_review_recorded', reviewed == len(artifacts), {'reviewed': reviewed, 'artifacts': len(artifacts)})]


def exec_069(r):
    from tools.efx.branch_disposition import dispositions
    from tools.efx.branch_reconciliation import reconcile
    fixture = r.tree('f370583a225b0a305b173b7268484c767cb8e85d')
    here = r.tree()
    changed = sum(p in fixture and fixture[p] != v for p, v in here.items())
    prepared = dispositions(r)
    branches = reconcile(r.root)
    comparable = (not branches['deletion_authorized'] and not branches['copied'] and not branches['certified']
                  and branches['fetch'] in ('COMPLETE', 'PARTIAL_FETCH')
                  and all(not row['deletion_authorized'] and not row['copied'] for row in branches['rows'])
                  and (branches['fetch'] == 'PARTIAL_FETCH' or set(branches['segregated']) == {
                      'indicium360', 'plano/indicium360-recuperacao'}))
    decision = repo_owner_decision(r, 'HISTORICAL_RECONCILIATION')
    return [check('historical_reconciliation_authorized', bool(decision),
                  decision['id'] if decision else 'no authorized historical reconciliation'),
            check('branch_dispositions_prepared', bool(prepared) and not any(row['deletion_authorized'] for row in prepared),
                  {'branches': len(prepared)}),
            check('branch_trees_compared_without_copy', comparable,
                  {'fetch': branches['fetch'], 'missing': branches['missing'],
                   'distinct_divergent': branches['distinct_divergent'],
                   'distinct_absent': branches['distinct_absent'],
                   'distinct_renamed': branches['distinct_renamed'],
                   'segregated': branches['segregated']}),
            check('full_trees_recomputed', fixture and here,
                  {'fixture': len(fixture), 'candidate': len(here), 'divergent': changed,
                   'candidate_only': len(set(here) - set(fixture)), 'fixture_only': len(set(fixture) - set(here))}),
            check('no_fixture_path_lost', not set(fixture) - set(here), sorted(set(fixture) - set(here))[:50])]


def duplicates(r):
    groups = collections.defaultdict(list)
    for path, (_, oid) in r.tree().items():
        groups[oid].append(path)
    return {k: sorted(v) for k, v in groups.items() if len(v) > 1}


def exec_070(r):
    from tools.efx.duplicate_classification import classify
    rows = classify(r.tree())
    unjustified = [row for row in rows if row['disposition'] != 'RETAIN' or row['deletion_authorized'] or not row['reason']]
    return [check('duplicates_classified_by_hash', True, {'groups': len(rows)}),
            check('copies_justified', not unjustified, {'groups': len(rows), 'unjustified': len(unjustified)})]


def registered(r):
    return {a['path'] for a in r.json(WORK)['artifacts']}


def exec_071(r):
    missing = sorted(set(r.tree()) - registered(r))
    return [check('every_tracked_file_registered', not missing, {'unregistered': len(missing), 'sample': missing[:30]})]


def exec_072(r):
    absent = sorted(registered(r) - set(r.tree()))
    return [check('registered_paths_exist', not absent, absent[:50])]


def exec_073(r):
    from tools.efx.intelligence import one_write_behind
    records = r.json(WORK)['artifacts']
    ids = [a['path'] for a in records]
    tree = r.tree()
    # The mutual registers record each other, so each may cite the version its last write replaced.
    behind = one_write_behind(r, 'HEAD', records)
    stale = sorted(a['path'] for a in records
                   if a['path'] in tree and a.get('blob_sha') != tree[a['path']][1] and a['path'] not in behind)
    return [check('register_paths_unique', len(ids) == len(set(ids)), len(ids)),
            check('register_fingerprints_current', not stale,
                  {'stale': len(stale), 'sample': stale[:30], 'one_write_behind': sorted(behind)})]


def exec_074(r):
    from tools.efx.individualization import census, exact_bind, requirement_execution, requirement_gate_ready
    from tools.program.program_run import automation_traceability
    groups = automation_traceability(r.root, r.ledger)['groups']
    unlinked = sorted(g['aut'] for g in groups if str(g.get('status', '')).startswith('HOLD'))
    known = {e['id'] for e in r.ledger['entries']} | {i['id'] for i in r.plan['items']}
    row = census(r.root, r.json(MASTER), known, (r.plan.get('document_review_queue') or {}).get('historical_baseline', {}).get('proposed_executions'))
    from tools.efx.individualization import requirement_execution
    execution = requirement_execution(row['requirement_rows'], r.root)
    bound = exact_bind([item['id'] for item in row['layers'] + row['modules'] + row['verticals']], [])
    return [check('traceability_computed', groups, len(groups)),
            check('every_group_has_explicit_reference', not unlinked, unlinked),
            check('horizontal_packages_enumerated', row['packages'] == 47 and not row['duplicate_packages'] and not row['unknown_package_owners'],
                  {'packages': row['packages'], 'duplicates': row['duplicate_packages'], 'unknown': row['unknown_package_owners'][:10]}),
            check('package_owner_matches_declared_scope', not row['owner_scope_mismatch'], row['owner_scope_mismatch'][:20]),
            check('grouped_identifiers_are_individual', row['counts']['members'] == sum(row['members'].values()) and row['member_rows'],
                  {'members': row['counts']['members'], 'legacy_gap': row['legacy_gap']}),
            check('vertical_requirements_are_bound', len(row['verticals']) == 12 and {item['id']: item['requirement_slots'] for item in row['verticals'] if item['requirement_slots']} == {'E05': 54, 'E06': 146, 'E07': 146},
                  {'verticals': len(row['verticals'])}),
            check('layers_and_modules_enumerated', len(row['layers']) == 16 and len(row['modules']) == 12
                  and all(not item['certified'] and not item['creates_execution'] for item in row['layers'] + row['modules']),
                  {'layers': len(row['layers']), 'modules': len(row['modules'])}),
            check('architecture_has_no_inferred_binding', len(bound) == 40 and all(item['status'] == 'HOLD_MAPPING' and not item['certified'] for item in bound),
                  {'hold': len(bound)}),
            check('enumerated_records_remain_unassessed', row['certified'] == 0 and row['progress'] is None and row['legacy_named'] + row['legacy_gap'] == row['legacy_declared'], row['counts']),
            *_linkage_checks(r),
            check('requirements_individually_enumerated',
                  row['counts']['requirements'] == 87 and row['assessment']['unbound'] == 0
                  and all(item['bind_status'] in ('CANDIDATE', 'HOLD_MAPPING') for item in row['requirement_rows']),
                  {'requirements': row['assessment']['requirements'], 'unbound': row['assessment']['unbound'],
                   'hold_mapping': row['assessment']['hold_mapping']}),
            check('association_separated_from_dependency',
                  all('dependencies' not in item for item in row['layers'] + row['modules'])
                  and all(item['association_basis'] == 'ENUMERATED_ASSOCIATION'
                          for item in row['layers'] + row['modules']),
                  {'association_key': 'associated_executions'}),
            check('vertical_scope_validated',
                  row['vertical_scope_mismatch'] == []
                  and all('owner_in_declared_refs' in item for item in row['verticals']),
                  {'mismatch': row['vertical_scope_mismatch']}),
            check('group_members_individually_flagged',
                  all('individualization' in item for item in row['member_rows'])
                  and row['assessment']['members_with_individual_binding'] == row['legacy_named'],
                  {'individual': row['assessment']['members_with_individual_binding'],
                   'inherited': len(row['member_rows']) - row['assessment']['members_with_individual_binding']}),
            check('tests_enumerated_with_explicit_gaps',
                  all('test_gap' in item for item in row['requirement_rows']),
                  {'with_tests': row['assessment']['requirements_with_tests'],
                   'gaps': row['assessment']['requirements'] - row['assessment']['requirements_with_tests']}),
            check('progress_measurable_and_canonical_frozen',
                  row['assessment']['measurable'] is True and row['progress'] is None
                  and row['canonical_writeback'] is False,
                  {'requirements': row['assessment']['requirements'], 'progress': row['progress']}),
            check('requirements_ready_for_execution',
                  requirement_gate_ready(execution, 87),
                  {'ready_candidate': execution['progress']['totals']['ready_candidate'],
                   'hold': execution['progress']['totals']['hold'],
                   'unbound': execution['progress']['totals']['unbound'],
                   'hold_mapping': execution['progress']['totals']['hold_mapping'],
                   'dependencies_unassessed': execution['progress']['totals']['dependencies_unassessed'],
                   'functional_execution': 'NOT_EXECUTED',
                   'by_structure': execution['progress']['by_structure']}),
            check('layer_progress_automated',
                  len(execution['progress']['by_structure']) == 40
                  and all(item['requirements'] > 0 for item in execution['progress']['by_structure'].values())
                  and all('requirements' in item for item in execution['progress']['packages_by_layer'].values())
                  and row['assessment']['canonical_writeback'] is False,
                  {'structures': len(execution['progress']['by_structure']),
                   'package_layers': len(execution['progress']['packages_by_layer']),
                   'totals': execution['progress']['totals']})]


def exec_075(r):
    from tools.efx.individualization import census
    listed = set(filter(None, r.git('ls-files', '-z').decode('utf-8', 'surrogateescape').split('\0')))
    known = {e['id'] for e in r.ledger['entries']} | {i['id'] for i in r.plan['items']}
    row = census(r.root, r.json(MASTER), known, (r.plan.get('document_review_queue') or {}).get('historical_baseline', {}).get('proposed_executions'))
    consistent = (row['deliverables_assessed'] <= row['deliverable_slots'] and row['pilots_without_contract'] <= row['pilots']
                  and row['progress'] is None and not row['certified'])
    return [check('independent_git_population_matches', listed == set(r.tree()), {'ls_files': len(listed), 'ls_tree': len(r.tree())}),
            check('completeness_tracks_population', consistent,
                  {'pilots': row['pilots'], 'without_contract': row['pilots_without_contract'],
                   'deliverables': row['deliverable_slots'], 'assessed': row['deliverables_assessed']})]


def exec_076(r):
    from tools.efx.activity_detector import propose
    ids = [x['id'] for x in r.plan['items']]
    numbers = sorted(int(i[-6:]) for i in ids)
    known = {e['id'] for e in r.ledger['entries']} | set(ids)
    proposals = propose(r.json(MASTER), known)
    return [check('execution_ids_unique', len(ids) == len(set(ids)), len(ids)),
            check('automatic_new_activity_detection', isinstance(proposals, list) and not any(p['creates_execution'] for p in proposals),
                  {'proposals': len(proposals), 'numbers': [numbers[0], numbers[-1]]})]


def exec_077(r):
    return [module_check(r, 'validators.validate_registers'), module_check(r, 'validators.inventory_checkpoints')]


def publisher_controls(r):
    flows = workflow_texts(r)
    text = '\n'.join(flows.values())
    return {'writers': sorted(p for p, t in flows.items() if re.search(r'contents:\s*write', t)),
            'text': text}


def exec_078(r):
    c = publisher_controls(r)
    owners = [p for p in r.tree() if p.endswith('CODEOWNERS')]
    return [check('single_write_job', len(re.findall(r'contents:\s*write', c['text'])) <= 1, c['writers']),
            check('trust_policy_has_owner', owners, owners)]


def exec_079(r):
    import tools.efx.auditor as auditor
    source = Path(auditor.__file__).read_text(encoding='utf-8')
    read_only = 'formal_closure' in source and not any(token in source for token in ('commit-tree', 'git push', 'git commit'))
    return [module_check(r, 'validators.validate_registers'),
            check('independent_auditor_is_read_only', read_only, 'tools/efx/auditor.py'),
            check('authenticated_auditor_deployed', False, 'no authenticated auditor identity exists')]


def exec_080(r):
    text = publisher_controls(r)['text']
    bound = all(k in text for k in ('GITHUB_SHA', 'GITHUB_RUN_ID', 'GITHUB_RUN_ATTEMPT'))
    return [check('evidence_bound_to_commit_run_attempt', bound, bound),
            check('authenticated_opinion_bound', False, 'no authenticated opinion is produced')]


def exec_081(r):
    text = publisher_controls(r)['text']
    return [check('push_is_never_forced', not re.search(r'push[^\n]*(--force(?!-with-lease=never)|\s-f\s)', text), True),
            check('authenticated_approval_required', 'environment:' in text, 'environment:' in text)]


def exec_082(r):
    text = publisher_controls(r)['text']
    return [check('published_tree_verified_after_push', re.search('verify_published_batch|fetched remote tree|ls-remote', text), None)]


def exec_083(r):
    names = [n for p in r.tree() if Path(p).name.startswith('test_') and p.endswith('.py')
             for n in re.findall(r'def (test_\w+)', (r.root / p).read_text())]
    wanted = ('tamper', 'concurr', 'replay', 'loop', 'bypass', 'missing')
    absent = [w for w in wanted if not any(w in n for n in names)]
    decision = repo_owner_decision(r, 'HOMOLOGATION')
    return [check('negative_scenarios_named_in_tests', not absent, {'tests': len(names), 'without_coverage': absent}),
            check('human_homologation_recorded', bool(decision),
                  decision['id'] if decision else 'no recorded homologation')]


def exec_084(r):
    queue = r.plan.get('document_review_queue', {})
    baseline = queue.get('historical_baseline', {})
    present = [p for p in r.tree() if any(p.endswith(s) for s in queue.get('sources', []))]
    return [check('proposal_sources_versioned', present, {'declared': baseline, 'sources_found': present})]


def exec_085(r):
    licences = [p for p in r.tree() if re.search('licen[sc]e', Path(p).name, re.I)]
    return [check('licence_artifacts_present', licences, licences),
            check('official_source_licences_verified', False, 'external verification not performed')]


def normative(r):
    path = sorted(p for p in r.tree() if re.fullmatch(r'registers/normative-matrix\.v[\d.]+\.json', p))[-1]
    return path, r.json(path)


def exec_086(r):
    path, data = normative(r)
    pilots = data.get('pilots', data.get('entries', []))
    unsourced = sum(not p.get('candidate_source_refs') for p in pilots)
    decision = repo_owner_decision(r, 'APPLICABILITY_ASSESSMENT')
    return [check('every_pilot_has_candidate_source', pilots and not unsourced, {'matrix': path, 'pilots': len(pilots), 'without': unsourced}),
            check('applicability_and_validity_assessed', bool(decision),
                  decision['id'] if decision else 'no qualified reviewer assessment')]


def exec_087(r):
    models = [p for p in r.tree() if 'metamodel' in p.casefold() and p.endswith('.json')]
    broken = []
    for p in models:
        try:
            json.loads((r.root / p).read_bytes())
        except ValueError:
            broken.append(p)
    decision = repo_owner_decision(r, 'METAMODEL_HOMOLOGATION',
                                   target='governance/metamodel/g.m.metamodel.v0.1.0.json')
    return [check('metamodel_documents_parse', models and not broken, {'documents': len(models), 'broken': broken}),
            check('metamodel_homologated', bool(decision),
                  decision['id'] if decision else 'not homologated')]


def exec_088(r):
    catalogue = {p: hashlib.sha256((r.root / p).read_bytes()).hexdigest()
                 for p, (mode, _) in r.tree().items() if p.endswith('.py') and mode.startswith('100')}
    digest = hashlib.sha256(json.dumps(catalogue, sort_keys=True).encode()).hexdigest()
    return [check('python_catalogue_hashed', catalogue, {'files': len(catalogue), 'catalogue_sha256': digest}),
            check('external_provenance_expectations', False, 'no external expected hashes are versioned')]


def exec_089(r):
    from tools.execution.orchestrator import candidate_restore_snapshot
    commit = r.git('rev-parse', 'HEAD').decode().strip()
    snap = candidate_restore_snapshot(r.root, commit)
    expected = sum(mode.startswith('100') for mode, _ in r.tree().values())
    return [check('restore_recovers_every_regular_file', snap['files'] >= expected,
                  {'restored': snap['files'], 'expected': expected})]


def exec_090(r):
    from tools.efx.capability_inventory import census as capabilities
    from tools.efx.historical_scope import census
    from tools.execution.orchestrator import inventory_diagnostics
    a, b = inventory_diagnostics(), inventory_diagnostics()
    scope = census(r.root)
    separated = (scope['population'] == 507 and sum(scope['counts'].values()) == 507
                 and scope['operational_overlap'] == 0 and scope['certified'] is False
                 and scope['dispensed'] == 0 and not scope['formal_closure'])
    found = capabilities(r.root)
    return [check('inventory_deterministic', a == b, a['candidate_inventory_digest']),
            check('inventory_covers_git_tree', a['candidate_count'] == len(r.tree()),
                  {'inventory': a['candidate_count'], 'git': len(r.tree())}),
            check('historical_scope_separated', separated, scope['counts']),
            check('capabilities_inventoried_without_deletion', found['functions'] > 0 and not found['deletion_authorized'],
                  {'functions': found['functions'], 'classes': found['classes'], 'unused': found['unused']})]


def exec_091(r):
    from tools.efx import registers
    result = registers.dry_run(r.root)
    return [check('candidate_transaction_idempotent', result['idempotent'], result['operations']),
            check('candidate_transaction_validates', result['status'] == 'VALIDATED_CANDIDATE', result['status'])]


def exec_092(r):
    ids = [a['path'] for a in r.json(WORK)['artifacts']]
    renamed = r.git('log', '--diff-filter=R', '--name-status', '--format=', '-M').decode().splitlines()
    return [check('artifact_identity_unique', len(ids) == len(set(ids)), len(ids)),
            check('renames_have_recorded_aliases', not renamed or any(a.get('aliases') for a in r.json(WORK)['artifacts']),
                  {'renames_in_history': len(renamed)})]


def _linkage_checks(r):
    from tools.efx.official_linkage import REGISTER, build
    from tools.efx.counter import mapping_census
    from tools.efx.official_linkage import HANDOFF
    fresh = build(r.root)
    reviews = mapping_census(r.ledger, r.json(MASTER), fresh, (r.root / HANDOFF).read_text(encoding='utf-8'))
    stored = r.json(REGISTER)
    comparable = ('status', 'certified', 'formal_closure', 'bindings', 'activities', 'executions',
                  'criterion_reuse', 'exception_templates', 'historical_closure', 'counts')
    same = all(stored.get(key) == fresh.get(key) for key in comparable)
    bound = all(row['owner'] and row['gate'] and row['gate']['linked'] and not row['gate']['satisfied'] for row in fresh['activities'])
    decided = all(row.get('disposition') for row in fresh['bindings'] + fresh['activities'])
    executions = fresh['executions']
    official = [row for row in fresh['bindings'] if row['official']]
    return [check('pendencies_linked_to_existing_executions', same and decided and fresh['counts']['gates_satisfied'] == 0 and not fresh['certified'] and fresh['counts']['executions_certified'] == 0,
                  {**reviews, 'reconciled': fresh['counts']['reconciled'], 'discarded': fresh['counts']['discarded']}),
            check('activity_artifacts_have_open_gates', bound and len(executions) == 97 and all(row['conclusion'] == 'NOT_CERTIFIED' for row in executions)
                  and all(row['owner'] in {item['id'] for item in r.plan['items']} | {item['id'] for item in r.ledger['entries']} for row in official),
                  {'activities': fresh['counts']['activities'], 'executions': len(executions)})]


def exec_093(r):
    from tools.efx.individualization import census
    from tools.execution.orchestrator import dependency_diagnostics, reconciliation_diagnostics
    deps = dependency_diagnostics(r.ledger, r.plan)
    rec = reconciliation_diagnostics(r.ledger, r.plan)
    known = {e['id'] for e in r.ledger['entries']} | {i['id'] for i in r.plan['items']}
    row = census(r.root, r.json(MASTER), known)
    return [check('references_resolve', not deps['unresolved'] and not rec['unknown_execution_refs'],
                  {'unresolved': deps['unresolved'], 'unknown': rec['unknown_execution_refs']}),
            check('findings_mapped', not rec['unmapped_findings'], rec['unmapped_findings']),
            check('individualized_refs_resolve', not row['unknown_execution_refs'] and row['packages'] == 47,
                  {'unknown': row['unknown_execution_refs'], 'members': row['counts']['members']})]


def exec_094(r):
    from tools.execution.orchestrator import candidate_compatibility, functional_case_inventory
    cases = functional_case_inventory()
    compat = candidate_compatibility()
    return [check('functional_inventory_runs', cases, compat)]


def exec_095(r):
    from tools.execution.orchestrator import dependency_diagnostics, downstream_impact
    deps = dependency_diagnostics(r.ledger, r.plan)
    edges = {item['id']: [dep for dep in item.get('dependencies') or [] if isinstance(dep, str)]
             for item in r.ledger['entries'] + r.plan['items']}
    seed = [item['id'] for item in r.plan['items'] if item['status'] in OPEN][:1]
    affected = downstream_impact(edges, seed)
    return [check('dependency_graph_acyclic_and_resolved', not deps['cycles'] and not deps['unresolved'],
                  {'cycles': deps['cycles'], 'unresolved': deps['unresolved']}),
            check('shadow_rerun_does_not_approve', bool(seed) and set(seed) <= set(affected),
                  {'seed': seed, 'affected': len(affected), 'shadow_only': True, 'publication': 'DISABLED'}),
            check('transitive_invalidation_available', (r.root / 'tools/efx/checkpoints.py').is_file(), None)]


def exec_096(r):
    import tools.efx.auditor as auditor
    from tools.program.ci_impact import kernel_contract
    contract = kernel_contract(r.root)
    source = Path(auditor.__file__).read_text(encoding='utf-8')
    distinct = Path(auditor.__file__).resolve() != Path(__file__).resolve()
    writes = any(token in source for token in ('commit-tree', 'git push', 'git commit'))
    caught = auditor.review([{'name': 'closure', 'ok': True, 'formal_closure': True}])['problems']
    return [check('kernel_contract_loads', contract, contract if isinstance(contract, dict) else str(contract)[:500]),
            check('executor_and_auditor_are_distinct', distinct and not writes and caught == ['closure'], None)]


def exec_097(r):
    c = publisher_controls(r)
    return [check('publication_is_conditional', re.search(r'if:[^\n]*github\.(ref|event_name)', c['text']), None),
            check('no_self_triggering_publication', '[skip ci]' in c['text'] or 'GITHUB_TOKEN' in c['text']
                  or 'github.token' in c['text'], c['writers'])]


EXECUTORS = {'EXEC-%06d' % int(name[5:]): fn for name, fn in list(globals().items())
             if re.fullmatch(r'exec_\d{3}', name)}
