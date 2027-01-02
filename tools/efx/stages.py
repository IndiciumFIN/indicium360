"""Existing M02 controls, extracted from efx-m02.yml without changing acceptance rules."""


def coverage():
    import json, os
    from pathlib import Path
    from collections import Counter
    root = Path(os.environ['RUNNER_TEMP']) / 'program'
    report = json.loads((root / 'macrolot-diagnostics.json').read_text())
    ledger = json.loads(Path('registers/execution/r.e.execution-ledger.register.json').read_text())
    plan = [e['completion_plan'] for e in ledger['entries'] if e.get('completion_plan', {}).get('items')][-1]
    if report['commit'] != os.environ['GITHUB_SHA'] or report['ledger_version'] != ledger['version']:
        raise SystemExit('MACROLOT_IDENTITY_MISMATCH')
    groups = {'ML-01': [47,48,49,63], 'ML-02': [64,65,66,69,70,71,72],
              'ML-03': [67,73,74,75,76,90,91,92,93,94,95],
              'ML-04': [78,79,80,81,82,83,96,97], 'ML-05': list(range(84,89)),
              'ML-06': [89], 'ML-07': [68,77]}
    active = [r['id'] for r in plan['items'] if r['status'] in {'PARCIAL','PLANEJADO','PENDENTE','EM_EXECUCAO'}]
    if len(active) != len(set(active)):
        raise SystemExit('DUPLICATE_ACTIVE_EXEC')
    mapping = {f'EXEC-{n:06}': group for group, nums in groups.items() for n in nums}
    results = {}
    for row in report['results']:
        results.setdefault(row['execution'], []).append(row['returncode'])
    lots = {}
    for eid in active:
        checks = results.get(eid, [])
        status = 'HOLD_NO_HANDLER' if not checks else 'HOLD_FAILED_CHECK' if any(checks) else 'DIAGNOSTIC_PASS_NOT_CLOSED'
        lots.setdefault(mapping.get(eid, 'HOLD_UNMAPPED'), []).append({'id': eid, 'status': status, 'returncodes': checks})
    output = {'source_commit': report['commit'], 'ledger_version': ledger['version'],
              'declared_remaining': plan.get('remaining'), 'computed_open': len(active),
              'orchestrator_returncode': int(os.environ['ORCHESTRATOR_RC']),
              'counts': dict(Counter(r['status'] for rows in lots.values() for r in rows)),
              'macrolots': lots, 'publication_authorized': False, 'formal_closure': False}
    (root / 'macrolot-coverage.json').write_text(json.dumps(output, indent=2) + chr(10))
    print(json.dumps(output['counts']))


def acceptance():
    import json, os, hashlib
    from pathlib import Path
    from concurrent.futures import ThreadPoolExecutor
    from tools.execution.orchestrator import candidate_closure_criteria
    root = Path(os.environ['RUNNER_TEMP']) / 'program'
    ledger = json.loads(Path('registers/execution/r.e.execution-ledger.register.json').read_text())
    plan = [e['completion_plan'] for e in ledger['entries'] if e.get('completion_plan',{}).get('items')][-1]
    coverage = json.loads((root / 'macrolot-coverage.json').read_text())
    functional = json.loads((root / 'wave-02-functional-execution.json').read_text())
    if any(x['source_commit'] != os.environ['GITHUB_SHA'] or x['ledger_version'] != ledger['version'] for x in (coverage,functional)):
        raise SystemExit('EXEC_VALIDATION_IDENTITY_MISMATCH')
    diagnostics = {r['id']:r for group in coverage['macrolots'].values() for r in group}
    # The census also lists historical and merged EXECs; acceptance covers only the diagnosed ones.
    criteria = [r for r in candidate_closure_criteria(ledger,plan) if r['id'] in diagnostics]
    if len(criteria)!=len(diagnostics) or {r['id'] for r in criteria}!=set(diagnostics):
        raise SystemExit('EXEC_ACCEPTANCE_COVERAGE_MISMATCH')
    def validate(row):
        diagnostic = diagnostics[row['id']]
        holds = []
        for key in ('missing','duplicates','open','unsubstantiated'):
            if row[key]:
                holds.append('CRITERIA_'+key.upper())
        if diagnostic['status']!='DIAGNOSTIC_PASS_NOT_CLOSED':
            holds.append('DIAGNOSTIC_NOT_PASS')
        if functional['status']=='FAIL':
            holds.append('FUNCTIONAL_SUITE_FAILED')
        holds.append('EXEC_SPECIFIC_FUNCTIONAL_EVIDENCE_UNVERIFIED')
        return {**row,'diagnostic':diagnostic['status'],'holds':holds,
                'status':'HOLD','formal_closure':False}
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(validate, sorted(criteria,key=lambda r:r['id'])))
    report = {'source_commit':os.environ['GITHUB_SHA'],'ledger_version':ledger['version'],
              'workers':8,'validated_count':len(results),'results':results,
              'input_sha256':{name:hashlib.sha256((root/name).read_bytes()).hexdigest()
                              for name in ('macrolot-coverage.json','wave-02-functional-execution.json')},
              'formal_closure':False,'canonical_mutation':False}
    (root/'wave-02-exec-acceptance.json').write_text(json.dumps(report,indent=2)+chr(10))
    print(json.dumps({'validated_count':len(results),'held':sum(r['status']=='HOLD' for r in results)}))


def dependencies():
    import json, os, hashlib
    from pathlib import Path
    from tools.execution.orchestrator import dependency_diagnostics, reconciliation_diagnostics, candidate_remaining_patch, register_candidates, materialize_candidate_batch
    root = Path(os.environ['RUNNER_TEMP']) / 'program'
    ledger = json.loads(Path('registers/execution/r.e.execution-ledger.register.json').read_text())
    plan = [e['completion_plan'] for e in ledger['entries'] if e.get('completion_plan',{}).get('items')][-1]
    deps = dependency_diagnostics(ledger,plan)
    diagnostics = reconciliation_diagnostics(ledger,plan)
    patch = candidate_remaining_patch(plan,diagnostics)
    proposals = register_candidates(Path.cwd(),ledger,plan,diagnostics)
    batch = materialize_candidate_batch(Path.cwd(),proposals)
    acceptance = json.loads((root/'wave-02-exec-acceptance.json').read_text())
    if acceptance['source_commit'] != os.environ['GITHUB_SHA'] or acceptance['ledger_version'] != ledger['version']:
        raise SystemExit('CHECKPOINT_IDENTITY_MISMATCH')
    states = {r['id']:r for r in acceptance['results']}
    queue = []
    for row in deps['active']:
        eid = row['id']
        holds = list(states[eid]['holds'])
        if deps['cycles'] or deps['unresolved']:
            holds.append('DEPENDENCY_GRAPH_UNQUALIFIED')
        if any(d['status'] not in ('MERGED','CONCLUIDO') for d in row['dependency_states']):
            holds.append('DEPENDENCY_OPEN')
        queue.append({'id':eid,'dependencies':row['dependencies'],'holds':sorted(set(holds)),
                      'status':'HOLD','retry_eligible':False})
    report = {'source_commit':os.environ['GITHUB_SHA'],'ledger_version':ledger['version'],
              'dependency_diagnostics':deps,'counter_patch':patch,
              'register_candidate_count':len(batch['files']),'queue':queue,
              'acceptance_sha256':hashlib.sha256((root/'wave-02-exec-acceptance.json').read_bytes()).hexdigest(),
              'checkpoint_scope':'CURRENT_RUN_ONLY','resume_authorized':False,
              'canonical_mutation':False,'formal_closure':False}
    (root/'guarded-execution-checkpoint.json').write_text(json.dumps(report,indent=2)+chr(10))


def readiness():
    import json, os
    from pathlib import Path
    from tools.m02.m02_run import operational_pin
    root = Path(os.environ['RUNNER_TEMP'])
    coverage = json.loads((root / 'program/macrolot-coverage.json').read_text())
    wave = json.loads((root / 'consolidation/wave-01-batch-execution.json').read_text())
    reconciliation = json.loads((root / 'consolidation/artifact-register-reconciliation.json').read_text())
    ledger = json.loads(Path('registers/execution/r.e.execution-ledger.register.json').read_text())
    plan = [e['completion_plan'] for e in ledger['entries'] if e.get('completion_plan',{}).get('items')][-1]
    # Coverage describes the candidate; in a PR the wave is measured against the pinned operational base.
    target = operational_pin(os.environ) or os.environ['GITHUB_SHA']
    if coverage['source_commit'] != os.environ['GITHUB_SHA'] or wave['target_commit'] != target:
        raise SystemExit('WAVE_SOURCE_IDENTITY_MISMATCH')
    rows = [r for group in coverage['macrolots'].values() for r in group]
    status = {r['id']:r['status'] for r in rows}
    if len(status)!=len(rows):
        raise SystemExit('DUPLICATE_WAVE_EXEC')
    partial = [r['id'] for r in plan['items'] if r['status']=='PARCIAL']
    planned = [r['id'] for r in plan['items'] if r['status'] in ('PLANEJADO','PENDENTE','EM_EXECUCAO')]
    if set(partial+planned)!=set(status):
        raise SystemExit('WAVE_EXEC_COVERAGE_MISMATCH')
    holds = ['WAVE01_FORMAL_CLOSURE_UNVERIFIED']
    if wave['conflict_count']:
        holds.append('CANDIDATE_CONFLICTS')
    if not reconciliation['scope_equivalence_verified']:
        holds.append('REGISTER_SCOPE_UNVERIFIED')
    if coverage['declared_remaining'] != coverage['computed_open']:
        holds.append('LEDGER_COUNTER_DIVERGENCE')
    output = {'source_commit':os.environ['GITHUB_SHA'],'ledger_version':ledger['version'],
              'wave01':{'status':'HOLD','holds':holds},
              'wave02':{'status':'PRECHECK_ONLY','partial':[{'id':i,'diagnostic':status[i]} for i in partial],
                        'planned':[{'id':i,'diagnostic':status[i]} for i in planned],
                        'functional_completion_verified':False,'execution_authorized':False},
              'wave03':{'status':'HOLD','holds':['WAVE02_FUNCTIONAL_COMPLETION_UNVERIFIED',
                        'AUTHENTICATED_AUDIT_REQUIRED','FINAL_HOMOLOGATION_REQUIRED','PUBLICATION_AUTHORIZATION_REQUIRED'],
                        'publication_authorized':False,'deletion_authorized':False}}
    (root / 'program/wave-pipeline-readiness.json').write_text(json.dumps(output,indent=2)+chr(10))
    print(json.dumps({'wave01':output['wave01'],'wave02':output['wave02']['status'],'wave03':output['wave03']}))


def discovery():
    import ast, hashlib, json, os, re, subprocess
    from pathlib import Path
    root = Path(os.environ['RUNNER_TEMP']) / 'program'
    coverage = json.loads((root / 'macrolot-coverage.json').read_text())
    missing = sorted(row['id'] for rows in coverage['macrolots'].values()
                     for row in rows if row['status'] == 'HOLD_NO_HANDLER')
    candidates = {eid: [] for eid in missing}
    # Existing symbols are explicit reuse hypotheses, not qualified handlers.
    reuse = {
        64: [('tools/program/program_run.py','m06_functional')],
        67: [('tools/program/program_run.py','kernel_integration_inventory')],
        68: [('tools/program/program_run.py','m10_bidirectional')],
        71: [('tools/m02/consolidation_ci.py','stage_reconciliation')],
        72: [('tools/m02/consolidation_ci.py','retirement_queue')],
        74: [('tools/program/program_run.py','reconcile_controls')],
        77: [('tools/program/program_run.py','m10_bidirectional')],
        78: [('tools/program/program_run.py','m07_integrity')],
        82: [('tools/execution/orchestrator.py','verify_published_batch')],
        88: [('validators/dependency_fingerprints.py','fingerprint_file')],
        92: [('tools/m02/consolidation_ci.py','tree_identities')],
        93: [('tools/program/program_run.py','aut03_inventory')],
        96: [('tools/program/ci_impact.py','kernel_contract')]
    }
    paths = subprocess.check_output(['git','ls-files','-z']).decode().split(chr(0))
    for name in paths:
        p = Path(name)
        if p.suffix != '.py' or not p.is_file() or p.is_symlink() or p.stat().st_size > 1048576:
            continue
        if not name.startswith(('tools/', 'validators/', 'tests/')):
            continue
        raw = p.read_bytes()
        try:
            source = raw.decode('utf-8')
            tree = ast.parse(source)
        except (UnicodeError, SyntaxError):
            continue
        symbols = sorted(n.name for n in tree.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)))
        for eid in set(re.findall(r'EXEC-[0-9]{6}', source)) & set(missing):
            candidates[eid].append({'path': name, 'sha256': hashlib.sha256(raw).hexdigest(),
                                    'symbols': symbols, 'qualification': 'REFERENCE_ONLY'})
    for eid in missing:
        for name, symbol in reuse.get(int(eid.split('-')[-1]), []):
            p = Path(name)
            if not p.is_file() or p.is_symlink():
                continue
            raw = p.read_bytes()
            tree = ast.parse(raw.decode('utf-8'))
            if any(isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name == symbol for n in tree.body):
                candidates[eid].append({'path':name,'sha256':hashlib.sha256(raw).hexdigest(),
                                        'symbols':[symbol],'qualification':'REUSE_HYPOTHESIS'})
    batches = []
    for offset in range(0, len(missing), 7):
        rows = [{'id': eid, 'candidates': candidates[eid],
                 'status': 'HOLD_SEMANTIC_QUALIFICATION' if candidates[eid] else 'HOLD_DISCOVERY_INCOMPLETE'}
                for eid in missing[offset:offset+7]]
        batches.append({'batch': len(batches)+1, 'activities': rows})
    output = {'source_commit': coverage['source_commit'], 'ledger_version': coverage['ledger_version'],
              'batch_size': 7, 'batches': batches, 'missing_count': len(missing),
              'candidate_count': sum(bool(v) for v in candidates.values()),
              'execution_authorized': False, 'canonical_mutation': False}
    (root / 'executor-discovery-batches.json').write_text(json.dumps(output, indent=2)+chr(10))
    print(json.dumps({k:v for k,v in output.items() if k != 'batches'}))


def queue():
    import json, os
    from pathlib import Path
    from tools.execution.orchestrator import reconciliation_diagnostics, candidate_remaining_patch, dependency_diagnostics
    root = Path(os.environ['RUNNER_TEMP']) / 'program'
    ledger = json.loads(Path('registers/execution/r.e.execution-ledger.register.json').read_text())
    plan = [e['completion_plan'] for e in ledger['entries'] if e.get('completion_plan', {}).get('items')][-1]
    coverage = json.loads((root / 'macrolot-coverage.json').read_text())
    discovery = json.loads((root / 'executor-discovery-batches.json').read_text())
    if any(d['source_commit'] != os.environ['GITHUB_SHA'] or d['ledger_version'] != ledger['version'] for d in (coverage, discovery)):
        raise SystemExit('QUEUE_INPUT_IDENTITY_MISMATCH')
    diag = reconciliation_diagnostics(ledger, plan)
    deps = dependency_diagnostics(ledger, plan)
    patch = candidate_remaining_patch(plan, diag)
    rows = []
    for lot, activities in sorted(coverage['macrolots'].items()):
        for activity in activities:
            rows.append({'id': activity['id'], 'macrolot': lot,
                         'status': activity['status'], 'closure_authorized': False})
    if len(rows) != diag['open_by_status'] or len({r['id'] for r in rows}) != len(rows):
        raise SystemExit('QUEUE_COVERAGE_MISMATCH')
    output = {'source_commit': os.environ['GITHUB_SHA'], 'ledger_version': ledger['version'],
              'counter_reconciliation': diag, 'guarded_counter_patch': patch,
              'dependency_diagnostics': deps, 'batches': [rows[i:i+5] for i in range(0,len(rows),5)],
              'execution_mode': 'DETERMINISTIC_CANDIDATE_ONLY', 'publication_authorized': False}
    (root / 'deterministic-execution-queue.json').write_text(json.dumps(output, indent=2)+chr(10))
    print(json.dumps({'open':len(rows),'batches':len(output['batches']),'counter_delta':diag['remaining_delta'],'patch_status':patch['status']}))


PILOT_TAG = 'refs/tags/backup/2026-12-31/test/efx-pilots'
PILOT_SHA = '613aaf8d3b69b84ee5250842bc5b506d6f361604'


def pilot_baseline(git):
    """Resolve the preserved historical pilot baseline."""
    import subprocess
    try:
        base = git('rev-parse', '--verify', PILOT_TAG + '^{commit}').decode().strip()
    except subprocess.CalledProcessError:
        raise SystemExit('PILOT_BASELINE_TAG_MISSING: ' + PILOT_TAG)
    if base != PILOT_SHA:
        raise SystemExit('PILOT_BASELINE_MISMATCH: ' + base)
    return base


def baseline():
    import json, os, subprocess, hashlib, re
    from pathlib import Path
    def git(*args):
        return subprocess.check_output(['git', *args])
    base = pilot_baseline(git)
    head = os.environ['GITHUB_SHA']
    commits = git('rev-list',base+'..'+head).decode().splitlines()
    paths = git('diff','--no-renames','--name-only','-z',base,head).decode().split(chr(0))
    rows = []
    for path in filter(None, paths):
        row = {'path':path,'status':'HOLD_EVIDENCE_MAPPING'}
        for label, ref in [('baseline',base),('candidate',head)]:
            p = subprocess.run(['git','show',ref+':'+path],capture_output=True)
            row[label+'_sha256'] = hashlib.sha256(p.stdout).hexdigest() if p.returncode == 0 else None
            if label == 'candidate' and p.returncode == 0 and len(p.stdout) <= 4194304:
                row['reference_candidates'] = sorted(set(re.findall(r'EXEC-[0-9]{6}|AUT-[0-9]{2}(?:[.][0-9]{2})?',p.stdout.decode('utf-8','replace'))))
        rows.append(row)
    registers = [r for r in rows if r['path'].startswith('registers/')]
    output = {'baseline_commit':base,'source_commit':head,'ahead_commits':commits,
              'behind_count':len(git('rev-list',head+'..'+base).splitlines()),
              'changed_paths':rows,'changed_registers':registers,
              'batches':[rows[i:i+5] for i in range(0,len(rows),5)],
              'formal_progress_recalculated':False,'publication_authorized':False}
    root = Path(os.environ['RUNNER_TEMP']) / 'program'
    (root / 'progress-baseline-reconciliation.json').write_text(json.dumps(output,indent=2)+chr(10))
    print(json.dumps({'ahead':len(commits),'paths':len(rows),'changed_registers':len(registers),'batches':len(output['batches'])}))
