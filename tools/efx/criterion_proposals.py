"""Evidence proposals for CHK-01 to CHK-13 of the open EXECs.

A proposal never exceeds PARCIAL, never approves a criterion and writes nothing
to the canonical registers. An EXEC without evidence stays PENDENTE.

CHK-07 comes from the per-EXEC executor, CHK-08 from test files that name the
EXEC and pass, CHK-09 from a successful CI run of the same commit that runs
those tests. CHK-01 to CHK-06 and CHK-10 only cite what the Ledger record and
the tree declare. CHK-11 to CHK-13 have no automatic source.
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

from tools.efx import checkpoints, executors, p0

CRITERIA = tuple('CHK-%02d' % i for i in range(1, 14))
UNSOURCED = {
    'CHK-11': 'register reconciliation is not proven per EXEC',
    'CHK-12': 'review and homologation require an authorised person',
    'CHK-13': 'the specific criterion needs its own acceptance test',
}
TEST_FILE = re.compile(r'(^|/)test_[^/]*\.py$')


def open_ids(repo):
    return sorted(r['id'] for r in repo.plan['items'] if r['status'] in executors.OPEN)


def tests_naming(repo, eid):
    """Test files whose text names this EXEC, with their blob ids."""
    number = eid.rsplit('-', 1)[1]
    pattern = re.compile(r'(EXEC[-_]?%s|exec_%03d)(?!\d)' % (number, int(number)), re.IGNORECASE)
    found = []
    for path, (_, oid) in sorted(repo.tree().items()):
        if TEST_FILE.search(path) and pattern.search((repo.root / path).read_text(encoding='utf-8', errors='replace')):
            found.append({'path': path, 'blob': oid})
    return found


def run_test(root, path):
    module = path[:-3].replace('/', '.')
    process = subprocess.run([sys.executable, '-B', '-m', 'unittest', module], cwd=root,
                             capture_output=True, text=True, timeout=600)
    ran = re.search(r'^Ran (\d+) tests?', process.stderr, re.MULTILINE)
    count = int(ran.group(1)) if ran else 0
    return {'returncode': process.returncode, 'tests': count, 'passed': process.returncode == 0 and count > 0}


def ci_suites(workflow):
    """Folders whose tests a workflow discovers, directly or through a suite loop."""
    folders = set(re.findall(r'unittest discover -s ([A-Za-z0-9_./-]+)', workflow))
    for loop in re.findall(r'for suite in ([^;\n]+); do', workflow):
        folders.update(loop.split())
    return folders


def checked_ci(ci, head):
    """A CI record counts only if it names a successful run of exactly this commit."""
    if ci is None:
        return None
    if ci.get('head_sha') != head:
        raise ValueError('CI_COMMIT_MISMATCH')
    if ci.get('conclusion') != 'success' or not ci.get('run_id'):
        raise ValueError('CI_NOT_SUCCESSFUL')
    return ci


def declared(record, commit_exists, contracts, known):
    """Evidence and residual for the criteria that rest on declared facts."""
    def fields(*names):
        return [{'ledger_field': n, 'value': record[n]} for n in names if record.get(n)]
    dependencies = record.get('dependencies') or []
    unknown = [d for d in dependencies if d not in known]
    checkpoint = record.get('implementation_checkpoint') or {}
    commit = checkpoint.get('commit') if isinstance(checkpoint, dict) else None
    return {
        'CHK-01': (fields('scope', 'scope_policy'), ['scope not confirmed by a person']),
        'CHK-02': (fields('subactivities', 'merged_from'), ['activities not reconciled one by one']),
        'CHK-03': ([{'implementation_commit': commit}] if commit and commit_exists(commit) else [],
                   ['deliverables not listed with versions']),
        'CHK-04': ([] if unknown else fields('dependencies'),
                   ['unknown dependency: ' + d for d in unknown] or ['dependencies not verified as satisfied']),
        'CHK-05': (fields('reuse_execution_refs', 'reuse_refs', 'candidate_control_refs'),
                   ['reuse assessment not recorded']),
        'CHK-06': (contracts, ['contracts not executed against this scope']),
        'CHK-10': (fields('reconciliation_reason', 'completion_review'),
                   ['open caveats not formalised by a person']),
    }


def proposal(eid, criterion, current, evidence, residual):
    return {'execution': eid, 'criterion': criterion, 'current_status': current,
            'proposed_status': 'PARCIAL' if evidence else current,
            'evidence': evidence, 'residual': residual,
            'disposition': 'HOLD_REVIEW', 'formal_closure': False}


def build(head, rows, ci=None):
    """rows: id, current statuses, executor checks, test results and whether CI runs them."""
    ci = checked_ci(ci, head)
    output = []
    for row in rows:
        passed = [c for c in row['checks'] if c['ok']]
        failed = [c['name'] for c in row['checks'] if not c['ok']]
        tests = [t for t in row['tests'] if t['passed']]
        in_ci = [t for t in tests if t['in_ci']]
        evidence = {
            'CHK-07': [{'commit': head, 'executor_check': c['name'], 'observed': c['observed']} for c in passed],
            'CHK-08': [{'commit': head, **{k: t[k] for k in ('path', 'blob', 'tests')}} for t in tests],
            'CHK-09': [{'commit': head, 'run_id': ci['run_id'], 'path': t['path']} for t in in_ci] if ci else [],
        }
        residual = {
            'CHK-07': failed or ['human confirmation that the checks cover the whole scope'],
            'CHK-08': ['failing: ' + t['path'] for t in row['tests'] if not t['passed']]
                      or (['positive and negative coverage not assessed'] if tests else ['no test names this EXEC']),
            'CHK-09': ['CI scope not confirmed by a person'] if evidence['CHK-09'] else ['no CI run tied to a test of this EXEC'],
        }
        for criterion, (items, pending) in row.get('declared', {}).items():
            evidence[criterion] = [{'commit': head, **item} for item in items]
            residual[criterion] = pending
        for criterion in CRITERIA:
            evidence.setdefault(criterion, [])
            residual.setdefault(criterion, [UNSOURCED.get(criterion, 'no evidence source')])
            current = row['current'][criterion]
            if current in ('APROVADO', 'NAO_APLICAVEL'):
                continue
            output.append(proposal(row['id'], criterion, current, evidence[criterion], residual[criterion]))
    return output


def collect(root, store_dir, workflow=None):
    from tools.execution.orchestrator import candidate_closure_criteria
    repo = executors.Repo(root)
    results, _ = p0.execute(repo, checkpoints.Store(store_dir))
    census = {r['id']: {c['id']: c['status'] for c in r['criteria']}
              for r in candidate_closure_criteria(repo.ledger, repo.plan)}
    suites = ci_suites((repo.root / workflow).read_text(encoding='utf-8')) if workflow else set()
    ran = {}
    rows = []
    records = {r['id']: r for r in repo.plan['items']}
    known = set(census)
    contracts = {p: (oid, (repo.root / p).read_text(encoding='utf-8', errors='replace'))
                 for p, (_, oid) in repo.tree().items() if p.endswith('.contract.json')}

    def commit_exists(commit):
        return subprocess.run(['git', 'cat-file', '-e', commit + '^{commit}'], cwd=repo.root,
                              capture_output=True).returncode == 0

    for eid in open_ids(repo):
        tests = []
        for test in tests_naming(repo, eid):
            path = test['path']
            if path not in ran:
                ran[path] = run_test(repo.root, path)
            tests.append({**test, **ran[path], 'in_ci': path.rsplit('/', 1)[0] in suites})
        naming = [{'contract': p, 'blob': oid} for p, (oid, text) in sorted(contracts.items())
                  if re.search(eid + r'(?!\d)', text)]
        rows.append({'id': eid, 'current': census[eid], 'checks': results[eid]['checks'], 'tests': tests,
                     'declared': declared(records[eid], commit_exists, naming, known)})
    return repo.git('rev-parse', 'HEAD').decode().strip(), rows


def project_evidence(ledger, plan, head, results):
    """Cover every existing criterion; only scope-matched executor observations
    can enrich current implementation evidence. A CI run is not yet complete
    inside its own job. Historical or merged rows need their original evidence."""
    from tools.execution.orchestrator import candidate_closure_criteria
    output = []
    for row in candidate_closure_criteria(ledger, plan):
        eid = row['id']
        checks = results.get(eid, {}).get('checks', [])
        if row['missing'] or row['duplicates']:
            raise ValueError('INCOMPLETE_CRITERION_POPULATION:' + eid)
        for criterion in row['criteria']:
            cid, state = criterion['id'], criterion['status']
            observations = []
            residual = ['scope-matched functional or implementation evidence required']
            if cid == 'CHK-07':
                observations = [{'source_commit': head, 'executor_check': c['name'], 'observed': c['observed']}
                                for c in checks if c['ok']]
                residual = ['failed check: ' + c['name'] for c in checks if not c['ok']]
                residual.append('complete delivery scope not inferred from diagnostic checks' if checks
                                else 'no current per-EXEC executor; reconcile historical or merged evidence')
            elif cid == 'CHK-09':
                residual = ['successful completed run tied to this criterion not yet authenticated']
            elif cid in UNSOURCED:
                residual = [UNSOURCED[cid]]
            output.append({'execution': eid, 'criterion': cid, 'description': criterion.get('description'),
                           'recorded_status': state, 'recorded_evidence': criterion.get('evidence', []),
                           'new_observations': observations, 'residual': residual,
                           'proposed_status': 'PARCIAL' if state == 'PENDENTE' and observations else state,
                           'formal_closure': False, 'canonical_writeback': False})
    return {'source_commit': head, 'status': 'HOLD_REVIEW', 'criteria': output,
            'executions': len({r['execution'] for r in output}), 'criteria_count': len(output),
            'with_new_observations': sum(bool(r['new_observations']) for r in output),
            'formal_closure': False, 'canonical_writeback': False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output')
    parser.add_argument('--checkpoints', required=True)
    parser.add_argument('--ci', help='JSON file with run_id, head_sha, conclusion and workflow path')
    args = parser.parse_args()
    ci = json.loads(Path(args.ci).read_text()) if args.ci else None
    head, rows = collect(Path(__file__).resolve().parents[2], args.checkpoints,
                         ci.get('workflow') if ci else None)
    proposals = build(head, rows, ci)
    Path(args.output).write_text(json.dumps(
        {'source_commit': head, 'proposals': proposals, 'canonical_write': False,
         'status': 'HOLD_REVIEW'}, indent=2, ensure_ascii=False) + chr(10), encoding='utf-8')
    summary = {c: sum(p['criterion'] == c and bool(p['evidence']) for p in proposals) for c in CRITERIA}
    print(json.dumps({'execs': len(rows), 'proposals': len(proposals), 'with_evidence': summary}))


if __name__ == '__main__':
    main()
