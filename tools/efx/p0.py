"""Run every P0 control and write verifiable evidence. Never closes anything.

    python3 -B -m tools.efx.p0 OUTPUT [--checkpoints DIR]
    python3 -B -m tools.efx.p0 OUTPUT --verify
"""
import argparse
import hashlib
import json
from pathlib import Path

from tools.efx import checkpoints, counter, registers
from tools.efx.executors import EXECUTORS, OPEN, Repo


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + '\n', encoding='utf-8')


def execute(repo, store):
    active = {r['id']: r for r in repo.plan['items'] if r['status'] in OPEN}
    head = repo.git('rev-parse', 'HEAD').decode().strip()
    # The commit is the input identity: several executors read history, not only the tree.
    dependencies = {e: r.get('dependencies') or [] for e, r in active.items()}
    keys = checkpoints.keys(head, dependencies)
    results, reused = {}, []
    from tools.efx.intelligence import ordered, supplement
    invalidated = set()
    for eid in ordered(repo.plan['items']):
        if eid not in active:
            continue
        saved = store.get(eid, keys[eid])
        if invalidated.intersection(dependencies[eid]):
            saved = None
        if saved is None:
            invalidated.add(eid)
            if eid not in EXECUTORS:
                saved = {'id': eid, 'status': 'HOLD_NO_EXECUTOR', 'checks': []}
            else:
                try:
                    checks = EXECUTORS[eid](repo) + supplement(repo, head, eid)
                    saved = {'id': eid, 'checks': checks,
                             'status': 'CHECKS_PASSED_NOT_CLOSED' if checks and all(c['ok'] for c in checks)
                             else 'HOLD_CHECKS'}
                except Exception as exc:  # an executor error is evidence of failure, never of success
                    saved = {'id': eid, 'checks': [], 'status': 'ERROR', 'error': type(exc).__name__ + ': ' + str(exc)[:500]}
            saved = json.loads(json.dumps(saved))
            if saved['status'] != 'ERROR':
                store.put(eid, keys[eid], saved)
        else:
            reused.append(eid)
        results[eid] = saved
    return results, reused


def eligibility(repo, results):
    from tools.execution.orchestrator import candidate_closure_criteria
    items = {r['id']: r for r in repo.plan['items']}
    rows = []
    for row in candidate_closure_criteria(repo.ledger, repo.plan):
        eid = row['id']
        if eid not in items or items[eid]['status'] not in OPEN:
            continue
        blockers = []
        if row['open'] or row['missing'] or row['duplicates'] or row['unsubstantiated']:
            blockers.append('CRITERIA_NOT_APPROVED')
        waiting = [d for d in items[eid].get('dependencies') or []
                   if items.get(d, {}).get('status') not in ('MERGED', 'CONCLUIDO')]
        if waiting:
            blockers.append('DEPENDENCY_OPEN')
        result = results.get(eid, {'status': 'HOLD_NO_EXECUTION_RESULT', 'checks': []})
        if result['status'] != 'CHECKS_PASSED_NOT_CLOSED':
            blockers.append(result['status'])
        rows.append({'id': eid, 'eligible': not blockers, 'blockers': blockers, 'open_criteria': row['open'],
                     'waiting_for': waiting,
                     'failed_checks': [c['name'] for c in result['checks'] if not c['ok']]})
    return rows


def certify(folder):
    files = sorted(p for p in folder.rglob('*') if p.is_file() and p.name != 'certificate.json')
    return {p.relative_to(folder).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in files}


def run(root, out, store_dir):
    repo = Repo(root)
    out = Path(out)
    if out.exists() and any(out.iterdir()):
        raise SystemExit('OUTPUT_NOT_EMPTY')
    results, reused = execute(repo, checkpoints.Store(store_dir))
    closure = eligibility(repo, results)
    transaction = registers.dry_run(root, export=out / 'candidate-registers')
    head = repo.git('rev-parse', 'HEAD').decode().strip()
    save(out / 'executions.json', results)
    save(out / 'eligibility.json', closure)
    save(out / 'counter.json', counter.reconcile(repo))
    formal_plan = counter.expanded_formal_plan(repo.ledger, repo.plan)
    save(out / 'formal-plan.json', formal_plan)
    from tools.efx.criterion_proposals import project_evidence
    evidence = project_evidence(repo.ledger, repo.plan, head, results)
    save(out / 'all-criterion-evidence.json', evidence)
    # EXEC-000074 / EXEC-000075: qualify the evidence before integrity certification.
    from tools.efx.qualification import qualify
    qualification = qualify(repo, head, results, evidence)
    save(out / 'criterion-qualification.json', qualification)
    print('AUTOMATION_CYCLE', json.dumps(qualification['automation_cycle']['summary'], sort_keys=True))
    print('VALIDATION_COVERAGE', json.dumps(qualification['validation_coverage'], sort_keys=True))
    print('SCOPED_EVIDENCE', json.dumps(qualification['qualified'], sort_keys=True))
    from tools.efx.intelligence import build
    report = build(repo, head, results, qualification, transaction)
    save(out / 'delivery-intelligence.json', report)
    print('DELIVERY_INTELLIGENCE', json.dumps(report['summary'], sort_keys=True))
    for eid, row in report['deliveries'].items():
        if 90 <= int(eid.split('-')[-1]) <= 96:
            print('ENGINE_RESULT', eid, row['execution'], row['failed'], row['qualified'])
    save(out / 'transaction.json', transaction)
    failed = sum(not c['ok'] for r in results.values() for c in r['checks'])
    summary = {'source_commit': head, 'open': len(results),
               'with_executor': sum(r['status'] != 'HOLD_NO_EXECUTOR' for r in results.values()),
               'checks_passed_not_closed': sorted(e for e, r in results.items() if r['status'] == 'CHECKS_PASSED_NOT_CLOSED'),
               'errors': sorted(e for e, r in results.items() if r['status'] == 'ERROR'),
               'failed_checks': failed, 'eligible_for_closure': sorted(r['id'] for r in closure if r['eligible']),
               'counter_delta': counter.census(repo.ledger)['declared'] - len(results),
               'transaction': transaction['status'], 'reused_checkpoints': len(reused),
               'formal_plan_population': len(formal_plan['items']),
               'criterion_evidence_population': evidence['criteria_count'],
               'technical_qualification': qualification['counts'],
               'executions_with_scoped_proof': len(qualification['qualified']),
               'criteria_with_new_observations': evidence['with_new_observations'],
               'formal_plan_pending': len(formal_plan['pending_formal_ids']),
               'formal_plan_lanes': formal_plan['counts'],
               'formal_closure': False, 'publication_authorized': False}
    save(out / 'summary.json', summary)
    save(out / 'certificate.json', {'source_commit': head, 'files': certify(out),
                                    'scope': 'INTEGRITY_ONLY_NOT_HOMOLOGATION'})
    print(json.dumps(summary, indent=2))
    return summary


def verify(root, out):
    out = Path(out)
    certificate = json.loads((out / 'certificate.json').read_bytes())
    head = Repo(root).git('rev-parse', 'HEAD').decode().strip()
    if certificate['source_commit'] != head:
        raise SystemExit('SOURCE_MISMATCH')
    if certificate['files'] != certify(out):
        raise SystemExit('EVIDENCE_MISMATCH')
    from tools.efx.qualification import qualify
    def read(name):
        return json.loads((out / name).read_bytes())
    replay = qualify(Repo(root), head, read('executions.json'), read('all-criterion-evidence.json'))
    if replay != read('criterion-qualification.json'):
        raise SystemExit('QUALIFICATION_REPLAY_MISMATCH')
    print('QUALIFICATION_REPLAY_OK', replay['counts'])
    from tools.efx.intelligence import build
    report = build(Repo(root), head, read('executions.json'), replay, read('transaction.json'))
    if report != read('delivery-intelligence.json'):
        raise SystemExit('INTELLIGENCE_REPLAY_MISMATCH')
    print('INTELLIGENCE_REPLAY_OK', report['summary'])
    print('VERIFIED', len(certificate['files']), 'files for', head)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('output')
    parser.add_argument('--checkpoints', default=None)
    parser.add_argument('--verify', action='store_true')
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[2]
    if args.verify:
        return verify(root, args.output)
    summary = run(root, args.output, args.checkpoints or str(args.output) + '-checkpoints')
    if summary['errors'] or summary['with_executor'] != summary['open']:
        raise SystemExit('EXECUTOR_COVERAGE_OR_ERROR')


if __name__ == '__main__':
    main()
