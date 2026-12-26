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
    if (heads.get(target) != sha or 'main' not in comparisons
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
    holds = []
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
        with open(os.environ['GITHUB_OUTPUT'], 'a') as output:
            print('eligible=' + str(not holds and not pr).lower(), file=output)
    result = dict(sha=sha, run=os.environ['GITHUB_RUN_ID'], attempt=os.environ['GITHUB_RUN_ATTEMPT'],
                  event=event, pr=os.getenv('EFX_PR'), phase='scope' if scope else 'governance',
                  holds=holds, formal_closure=False, publication_authorized=False)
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
