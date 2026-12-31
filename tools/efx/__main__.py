"""Candidate-only EFX pipeline. All inputs and outputs belong to this Actions job."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

from tools.efx import stages

LEDGER = Path('registers/execution/r.e.execution-ledger.register.json')
PHASES = ('audit', 'reconcile', 'execute', 'certify', 'finalize')
OUTPUTS = {
    'audit': ['macrolot-diagnostics', 'macrolot-coverage'],
    'reconcile': ['progress-baseline-reconciliation', 'executor-discovery-batches'],
    'execute': ['wave-02-exec-acceptance', 'guarded-execution-checkpoint',
                'deterministic-execution-queue'],
    'certify': ['wave-pipeline-readiness'],
    'finalize': ['central-result'],
}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save(path, obj):
    tmp = path.with_suffix('.tmp')
    tmp.write_text(json.dumps(obj, indent=2, sort_keys=True) + '\n')
    tmp.replace(path)


def index(rows, key='id'):
    result = {row[key]: row for row in rows}
    if len(result) != len(rows):
        raise ValueError('DUPLICATE_ID')
    return result


def branch_summary(report, history, sha):
    heads = report['branches']
    target = 'ChuchuBeleza'
    comparisons = index(history['comparisons'], 'branch')
    if (heads.get(target) != sha or 'main' in heads or 'main' in comparisons or not comparisons
            or history['branch_count'] != len(heads)
            or set(comparisons) != set(heads) - {target}
            or any(r['target'] != target or r['target_commit'] != sha
                   for r in (report, history))):
        raise ValueError('BRANCH_CENSUS_MISMATCH')
    commits = {}
    for name, row in comparisons.items():
        if row['source_commit'] != heads[name] or row['target_commit'] != sha:
            raise ValueError('BRANCH_IDENTITY_MISMATCH')
        for oid in row['source_only']:
            commits.setdefault(oid, []).append(name)
    return {'heads': heads, 'distinct_source_commits': len(commits),
            'branches_with_exclusive_history': sum(bool(r['source_only']) for r in comparisons.values()),
            'review_by_commit': commits, 'deletion_authorized': False}


def waves(rows):
    graph = index(rows)
    todo = set(graph)
    result = []
    while todo:
        ready = sorted(k for k in todo if not todo.intersection(graph[k]['dependencies']))
        if not ready:
            raise ValueError('DEPENDENCY_CYCLE')
        result.append(ready)
        todo.difference_update(ready)
    return result


def retry_read(fn):
    for attempt in range(3):
        try:
            return fn()
        except (TimeoutError, BlockingIOError):
            if attempt == 2:
                raise
            time.sleep(0.25 * 2**attempt)


def finalize(root, sha, branches):
    def read(name):
        return json.loads((root / (name + '.json')).read_bytes())
    queue = read('deterministic-execution-queue')
    checkpoint = read('guarded-execution-checkpoint')
    coverage = read('macrolot-coverage')
    acceptance = read('wave-02-exec-acceptance')
    deps = queue['dependency_diagnostics']
    if deps['cycles'] or deps['unresolved']:
        raise ValueError('INVALID_DEPENDENCY_GRAPH')
    active = index(deps['active'])
    held = index(checkpoint['queue'])
    checks = index(acceptance['results'])
    planned = index([r for batch in queue['batches'] for r in batch])
    if (not (active.keys() == held.keys() == checks.keys() == planned.keys())
            or len(active) != coverage['computed_open']
            or checkpoint['acceptance_sha256'] != digest(root / 'wave-02-exec-acceptance.json')):
        raise ValueError('EXEC_SCOPE_MISMATCH')
    for eid, row in active.items():
        if (held[eid]['dependencies'] != row['dependencies']
                or not set(checks[eid]['holds']).issubset(held[eid]['holds'])
                or held[eid]['status'] != 'HOLD' or planned[eid]['closure_authorized']):
            raise ValueError('UNQUALIFIED_TRANSITION:' + eid)
    result = {'source_commit': sha, 'ledger_version': coverage['ledger_version'],
              'branches': branches, 'open': len(active), 'holds': held,
              'counter_delta': queue['counter_reconciliation']['remaining_delta'],
              'dependency_layers': waves(deps['active']), 'status': 'HOLD',
              'formal_closure': False, 'publication_authorized': False,
              'orchestrator_returncode': coverage['orchestrator_returncode']}
    save(root / 'central-result.json', result)
    if coverage['orchestrator_returncode'] or 'HOLD_UNMAPPED' in coverage['macrolots']:
        raise ValueError('FAILED_OR_UNMAPPED_DIAGNOSTIC')


def pipeline(root, identity, actions, stop, resume):
    checkpoint = root / 'central-checkpoint.json'
    state = {'identity': identity, 'completed': {}}
    if resume and checkpoint.is_file():
        previous = json.loads(checkpoint.read_bytes())
        if previous['identity'] == identity:
            state = previous
    for phase in PHASES:
        paths = [root / (name + '.json') for name in OUTPUTS[phase]]
        def hashes():
            return {p.name: digest(p) for p in paths}
        done = state['completed']
        if phase in done and all(p.is_file() for p in paths) and hashes() == done[phase]:
            print('REUSED', phase)
        else:
            for downstream in PHASES[PHASES.index(phase):]:
                done.pop(downstream, None)
            save(checkpoint, state)
            actions[phase]()
            done[phase] = hashes()
            save(checkpoint, state)
            print('EXECUTED', phase)
        if phase == stop:
            break


def protection_diff(expected, observed):
    """Compare only data returned. Never assume omitted bypass or update options."""
    drift, unknown = [], []
    for key in ('name','target','enforcement','bypass_actors'):
        if key not in observed:
            unknown.append(key)
        elif observed[key] != expected[key]:
            drift.append(key)
    def refs(obj):
        ref = obj.get('conditions',{}).get('ref_name',{})
        return {key:sorted(value) for key,value in ref.items()}
    if refs(expected) != refs(observed):
        drift.append('conditions')
    actual = {r['type']:r for r in observed.get('rules',[])}
    if sorted(r['type'] for r in expected['rules']) != sorted(r['type'] for r in observed.get('rules',[])):
        drift.append('rules')
    for rule in expected['rules']:
        attrs = actual.get(rule['type'],{}).get('parameters',{})
        for key,value in rule.get('parameters',{}).items():
            if key not in attrs:
                unknown.append(key)
            elif value != attrs[key]:
                drift.append(key)
    return {'drift':drift,'unverified':unknown}


def live_rules():
    import http.client
    manifest = json.loads(Path('governance/g.efx-rulesets-observation.contract.json').read_bytes())
    entries = manifest['rulesets']
    ids = {entry['id'] for entry in entries}
    if ids != {30582148, 30582157, 30582164, 30582172, 30601320, 30943962} or len(ids) != len(entries):
        raise ValueError('RULESET_IDENTITY')
    # The separately protected main and mandatory reviewed PR are not relaxed.
    by_id = {entry['id']: entry for entry in entries}
    isolation, protection = by_id[30582172], by_id[30943962]
    if (isolation['enforcement'] != 'active' or isolation['bypass_actors']
            or {r['type'] for r in isolation['rules']} != {'creation', 'update', 'deletion', 'non_fast_forward'}
            or isolation['conditions']['ref_name'] != {'include':['refs/heads/main'],'exclude':[]}
            or protection['enforcement'] != 'active' or protection['bypass_actors']
            or {r['type'] for r in protection['rules']} != {'deletion', 'non_fast_forward', 'pull_request'}
            or set(protection['conditions']['ref_name']['include']) != {'refs/heads/main','refs/heads/ChuchuBeleza'}
            or protection['conditions']['ref_name']['exclude']
            or next(r['parameters']['required_approving_review_count'] for r in protection['rules'] if r['type']=='pull_request') < 1):
        raise ValueError('INVALID_RULESET_CONTRACT')
    token = os.getenv('EFX_APPROVAL_TOKEN')
    results = {}
    for expected in entries:
        rid = expected['id']
        client = http.client.HTTPSConnection('api.github.com',timeout=6)
        try:
            headers = {'User-Agent':'EFX','Accept':'application/vnd.github+json'}
            if token:
                headers['Authorization'] = 'Bearer ' + token
            client.request('GET',f'/repos/IndiciumFIN/indicium360/rulesets/{rid}',headers=headers)
            response = client.getresponse()
            if response.status != 200:
                results[rid] = {'unverified':['HTTP_'+str(response.status)],'drift':[]}
                continue
            observed = json.loads(response.read())
            results[rid] = protection_diff(expected,observed)
            if observed.get('id') != rid or observed.get('source') != 'IndiciumFIN/indicium360':
                results[rid]['drift'].append('identity')
        except (OSError,http.client.HTTPException,ValueError,KeyError,TypeError):
            results[rid] = {'unverified':['READ_FAILED'],'drift':[]}
        finally:
            client.close()
    return results


def policy_preflight(sha):
    from tools.program.program_run import policy_inventory
    report = policy_inventory(Path.cwd(), json.loads(LEDGER.read_bytes()))
    report['rulesets'] = live_rules()
    report['sha'] = sha
    errors = [k for k in ('syntax_errors','open_without_executor','criterion_schema_gaps',
                          'dependency_cycles','unresolved_dependencies') if report[k]]
    if report['epic_5']['errors'] or report['epic_5']['missing']:
        errors.append('EPIC_5_COVERAGE')
    if report['write_enabled'] is not False:
        errors.append('WRITE_NOT_AUTHORIZED')
    if any(r['drift'] for r in report['rulesets'].values()):
        errors.append('RULESET_DRIFT')
    if any(row['status'] != 'HOLD_EVIDENCE' for row in report['policies'].values()):
        errors.append('CHECK_POLICY_MAPPING')
    if report['identifier_errors']:
        errors.append('IDENTIFIER_RECONCILIATION')
    if report['closure_validation_errors']:
        errors.append('CLOSURE_STRUCTURE_OR_EVIDENCE')
    report['blocking_errors'] = errors
    print('EXEC-000094 ' + json.dumps(report,sort_keys=True))
    with open(os.environ['GITHUB_STEP_SUMMARY'],'a') as out:
        print('### EXEC-000094 — Policy and CI coverage', file=out)
        print('Evidence pending. Direct job labels are not functional coverage.',file=out)
        print('~~~json',json.dumps(report,indent=2,sort_keys=True),'~~~',sep='\n',file=out)
    if errors:
        raise SystemExit('INTEGRITY_GATE ' + ','.join(errors))
    if any(r['unverified'] for r in report['rulesets'].values()):
        print('::warning::RULESET_FIELDS_UNVERIFIED — administrative certification on hold')
    if report['delta'] or not report['pointer']['blob_matches'] or not report['pointer']['counter_matches_active_plan']:
        print('::warning::REGISTER_RECONCILIATION_REQUIRED — no publication or closure')


def dynamic_main_references(path, source):
    """Detect explicit operational ref usage; not a proof of transitive isolation."""
    import re
    findings = []
    patterns = (
        r"\b(?:origin|upstream)/main\b",
        r"\bref:\s*['\"]?main\b",
        r"\b(?:checkout|switch|merge|rebase|reset|fetch)\s+(?:origin\s+)?main\b",
        r"@(?:refs/heads/)?main\b",
    )
    for number, line in enumerate(source.splitlines(), 1):
        if line.lstrip().startswith('#'):
            continue
        # Explicit negative refspecs and rejection predicates are not dependencies.
        if any(re.search(pattern, line) for pattern in patterns):
            findings.append({'path': str(path), 'line': number})
    return findings


def isolation_dependency_paths(graph, roots, findings):
    """Reuse pinned extraction edges; report shortest reachable paths, including cycles safely."""
    from collections import deque
    adjacency = {}
    for source, target in graph['edges']:
        adjacency.setdefault(source, set()).add(target)
    targets = {row['path'] for row in findings}
    paths = []
    reached = set()
    for root in sorted(set(roots)):
        queue = deque([(root,)])
        seen = {root}
        while queue:
            chain = queue.popleft()
            node = chain[-1]
            reached.add(node)
            if node in targets:
                paths.append(list(chain))
            for target in sorted(adjacency.get(node, ())):
                if target not in seen:
                    seen.add(target)
                    queue.append(chain + (target,))
    return {'paths': paths, 'reachable_count': len(reached),
            'unresolved': [row for row in graph['unresolved'] if row[0] in reached],
            'skipped': [row for row in graph['skipped'] if row[0] in reached],
            'coverage': graph['coverage'], 'transitive_certification': False}


def workflow_gate(scope=False):
    ref = os.environ.get('GITHUB_REF', '')
    event = os.environ.get('GITHUB_EVENT_NAME')
    pr = event == 'pull_request' and os.getenv('GITHUB_BASE_REF') == 'ChuchuBeleza' and os.getenv('GITHUB_HEAD_REF') != 'main'
    if os.getenv('GITHUB_ACTIONS') != 'true' or not (pr or (
            event in ('push', 'workflow_dispatch') and ref == 'refs/heads/ChuchuBeleza')):
        raise SystemExit('WORKFLOW_OUTSIDE_SCOPE')
    sha = os.environ['GITHUB_SHA']
    if subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip() != sha:
        raise SystemExit('CHECKOUT_MISMATCH')
    if not scope:
        subprocess.run(['ruby', 'tools/program/validate_workflows.rb'], check=True)
        policy_preflight(sha)
        from validators.validate_registers import validate_activity_names_at_root
        naming_errors = validate_activity_names_at_root(Path.cwd())
        if naming_errors:
            raise SystemExit(json.dumps(naming_errors))
        from tools.efx.artifact_ownership import build as build_ownership
        ownership = build_ownership(Path.cwd())
        with open(os.environ['GITHUB_STEP_SUMMARY'], 'a') as out:
            print('### EXEC-000071 / EXEC-000074 / EXEC-000075 — Artifact ownership candidate', file=out)
            print(json.dumps(ownership['counts'], ensure_ascii=False), file=out)
            print('Certificate: NOT_ISSUED; ownership is not functional acceptance.', file=out)
        if ownership['status'] != 'CANDIDATE_MAPPING_COMPLETE':
            raise SystemExit('ARTIFACT_OWNERSHIP_GATE ' + json.dumps(ownership['new_activity_review']))
        # PR is read-only: validate the six generated documents in the runner temp dir,
        # log only their identities, and discard them; operational publication stays gated.
        if pr:
            from tools.efx.artifact_ownership import validate_pr_dossier
            event_payload = json.loads(Path(os.environ['GITHUB_EVENT_PATH']).read_bytes())
            pr_check = validate_pr_dossier(Path.cwd(), event_payload['pull_request']['base']['sha'],
                                           event_payload['pull_request'].get('body') or '')
            print('EFX_PR_STANDARD ' + json.dumps(pr_check, sort_keys=True))
            allowed_pr_statuses = {'NOT_APPLICABLE', 'PASS_CANDIDATE_STANDARD', 'PASS_CANDIDATE_V3'}
            if (pr_check.get('status') not in allowed_pr_statuses or pr_check.get('errors')
                    or pr_check.get('holds')):
                raise SystemExit('PR_STANDARD_VALIDATION_BLOCKED')
            import tempfile
            from tools.efx.inventory_sync import apply as export_inventory
            with tempfile.TemporaryDirectory(prefix='efx-ownership-', dir=os.environ['RUNNER_TEMP']) as folder:
                result = export_inventory(Path.cwd(), Path(folder), ownership)
                if not result['applied']:
                    raise SystemExit('HOLD_INVENTORY_RECONCILIATION ' + json.dumps(result))
                evidence = {p.name: digest(p) for p in sorted(Path(folder).glob('candidate-*.json'))}
                if len(evidence) != 6:
                    raise SystemExit('CANDIDATE_TRANSACTION_INCOMPLETE')
                summary = {'source_commit': sha, 'counts': ownership['counts'],
                           'transaction': result, 'sha256': evidence, 'formal_closure': False}
                print('EFX_ARTIFACT_TRANSACTION ' + json.dumps(summary, sort_keys=True))
                with open(os.environ['GITHUB_STEP_SUMMARY'], 'a') as out:
                    print('### Read-only candidate transaction', file=out)
                    print(json.dumps(summary, sort_keys=True), file=out)

    holds = []
    isolation_findings = []
    dependency_diagnostics = None
    if scope:
        markers = {
            'tools/m02/m02_run.py': "branches['main']",
            'tools/m02/disposition.py': "target='main'",
            'tools/program/program_run.py': "branches['main']",
            'tools/program/hold_review.py': "branches['main']",
            'tools/execution/orchestrator.py': 'heads.get("main")',
            'tools/efx/executors.py': 'MAIN-INVENTORY.json',
            'tools/efx/__main__.py': "'main' not in " + "comparisons",
            '.github/workflows/pilot-candidate.yml': '6dfec93cadf69ff8f872e324518e23db3871dea5',
        }
        holds = [path for path, marker in markers.items() if marker in Path(path).read_text()]
        paths = subprocess.check_output(['git', 'ls-files', '-z', '--', '.github/workflows', 'tools'], text=True).split('\0')
        for name in sorted(filter(None, paths)):
            path = Path(name)
            if path.suffix not in ('.py', '.rb', '.sh', '.js', '.yml', '.yaml') or path.name.startswith('test_') or path.name.endswith('_test.py') or path == Path(__file__).resolve().relative_to(Path.cwd()):
                continue
            isolation_findings.extend(dynamic_main_references(path, path.read_text(encoding='utf-8')))
        sys.path.insert(0, str(Path('tools/m02').resolve()))
        from dependency_extraction import extract
        graph = extract(Path.cwd(), sha)
        roots = [name for name in paths if name.startswith('.github/workflows/') and name.endswith(('.yml', '.yaml'))]
        dependency_diagnostics = isolation_dependency_paths(graph, roots, isolation_findings)
        holds = sorted(set(holds + [row['path'] for row in isolation_findings]))
        with open(os.environ['GITHUB_OUTPUT'], 'a') as output:
            print('eligible=' + str(not holds and not pr).lower(), file=output)
        if pr:
            from tools.efx.runtime_coverage import measure
            projection = Path('.efx-projection-inputs').resolve()
            if projection.is_dir():
                os.environ['EFX_PROJECTION_REPO'] = str(projection)
            observed = measure(Path.cwd())
            summary = {k:v for k,v in observed.items() if not k.endswith('_functions')}
            summary['source_commit'] = sha
            print('EFX_RUNTIME_COVERAGE ' + json.dumps(summary, sort_keys=True))
            if not observed['runtime_gate_passed']:
                raise SystemExit('HOLD_RUNTIME_COVERAGE')

    result = dict(sha=sha, run=os.environ['GITHUB_RUN_ID'], attempt=os.environ['GITHUB_RUN_ATTEMPT'],
                  event=event, pr=os.getenv('EFX_PR'), phase='scope' if scope else 'governance',
                  holds=holds, isolation_findings=isolation_findings, dependency_diagnostics=dependency_diagnostics, formal_closure=False, publication_authorized=False)
    print(json.dumps(result))
    with open(os.environ['GITHUB_STEP_SUMMARY'], 'a') as out:
        print('### EFX ' + ('HOLD — isolated branch dependencies' if holds else 'workflow verification'), file=out)
        print(json.dumps(result), file=out)
    if holds:
        print('::warning::HOLD_MAIN_ISOLATION — operational jobs blocked')


def main():
    if sys.argv[1:] in (['--governance'], ['--check-scope']):
        return workflow_gate(sys.argv[1] == '--check-scope')
    parser = argparse.ArgumentParser()
    parser.add_argument('phase', choices=PHASES, nargs='?', default='finalize')
    parser.add_argument('--all', required=True, action='store_true')
    parser.add_argument('--resume', action='store_true')
    args = parser.parse_args()
    if os.getenv('GITHUB_ACTIONS') != 'true' or os.getenv('GITHUB_REF') != 'refs/heads/ChuchuBeleza':
        raise SystemExit('CANDIDATE_ACTIONS_ONLY')
    sha = os.environ['GITHUB_SHA']
    if subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip() != sha:
        raise SystemExit('CHECKOUT_MISMATCH')
    root = Path(os.environ['RUNNER_TEMP']) / 'program'
    source = root.parent / 'consolidation'
    inputs = [LEDGER, root / 'wave-02-functional-execution.json'] + [
        source / (n + '.json') for n in ('report', 'branch-history-reconciliation',
        'wave-01-batch-execution', 'artifact-register-reconciliation')]
    identity = {'sha': sha, 'run': os.environ['GITHUB_RUN_ID'],
                'attempt': os.environ['GITHUB_RUN_ATTEMPT'],
                'inputs': retry_read(lambda: {p.name: digest(p) for p in inputs})}
    branches = branch_summary(json.loads(inputs[2].read_bytes()), json.loads(inputs[3].read_bytes()), sha)

    def audit():
        with (root / 'macrolot-diagnostics.json').open('wb') as out:
            rc = subprocess.run([sys.executable, '-B', '-m', 'tools.execution.orchestrator'],
                                stdout=out, timeout=600).returncode
        os.environ['ORCHESTRATOR_RC'] = str(rc)
        stages.coverage()
        if rc:
            raise SystemExit('ORCHESTRATOR_FAILED')

    def reconcile():
        stages.baseline()
        stages.discovery()

    def execute():
        stages.acceptance()
        stages.dependencies()
        stages.queue()

    actions = {'audit': audit, 'reconcile': reconcile, 'execute': execute,
               'certify': stages.readiness, 'finalize': lambda: finalize(root, sha, branches)}
    pipeline(root, identity, actions, args.phase, args.resume)
    if args.phase == 'finalize':
        result = json.loads((root / 'central-result.json').read_bytes())
        print('Technical controls only:', result['status'], 'open:', result['open'],
              'counter delta:', result['counter_delta'])


if __name__ == '__main__':
    main()
