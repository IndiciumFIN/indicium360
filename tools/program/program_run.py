"""Evidence runner for M01 and M03-M12. Writes reports only; approves, merges and deletes nothing."""
import argparse, hashlib, json, os, re, subprocess, sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'tools' / 'm02'))
from dependency_extraction import extract
from tree_inventory import inventory
from format_validation import validate
from m02_run import operational_pin
from tools.efx.review_conditions import ACCEPTED_DRIFT, CANDIDATE_COMMIT

LEDGER = 'registers/execution/r.e.execution-ledger.register.json'
WORK = 'registers/work-status/r.w.artifact-work-status.register.json'
PLAN = 'planning/p.m.master-plan.plan.json'
# Absorption declared in the v1.0 closure plan.
ABSORPTION = {63: range(50, 54), 64: range(54, 56), 65: range(56, 58), 66: range(58, 59),
              67: range(59, 61), 68: range(61, 63)}
FIELDS = ('identification', 'scope', 'dependencies', 'implementation', 'validation', 'evidence',
          'reservations', 'closure', 'provenance')


def exec_id(number):
    return f'EXEC-{number:06d}'


def git(repo, *args, ok=(0,)):
    done = subprocess.run(['git', '-C', str(repo), *args], capture_output=True, text=True, errors='replace', timeout=300)
    if done.returncode not in ok:
        raise RuntimeError(done.stderr)
    return done.returncode, done.stdout


def load(path):
    return json.loads((ROOT / path).read_text(encoding='utf-8'))


def rows_by_id(ledger):
    """Canonical entry per EXEC, plus the latest active-plan item when present."""
    direct = {e['id']: e for e in ledger['entries']}
    if len(direct) != len(ledger['entries']):
        raise ValueError('Duplicate direct execution IDs')
    plans = [entry['completion_plan'] for entry in ledger['entries'] if 'completion_plan' in entry]
    if not plans or not plans[-1].get('items'):
        raise ValueError('Missing active execution plan')
    items = plans[-1]['items']
    planned = {item['id']: item for item in items}
    if len(planned) != len(items):
        raise ValueError('Duplicate active execution IDs')
    return direct, planned


POLICY_EXEC = {
    'naming': 'EXEC-000063',
    'retention': 'EXEC-000063',
    'review': 'EXEC-000067',
    'normative': 'EXEC-000086',
    'approval': 'EXEC-000080',
    'automation': 'EXEC-000094',
    'migration': 'EXEC-000092',
    'execution_registration': 'EXEC-000076',
    'audited_automation': 'EXEC-000081',
    'nonblocking_preparation': 'EXEC-000075',
}
REMAINDER_POLICY = {
    'comparação semântica de escopo e requisitos originais (revisão humana)': 'review',
    'comparar requisito a requisito; MERGED não comprova absorção': 'execution_registration',
    'vincular contrato a cada piloto': 'review',
    'homologar contratos de governança (pessoa autorizada)': 'approval',
    'proteger a main (configuração do GitHub)': 'automation',
    'definir a licença (decisão do titular)': 'normative',
    'verificar vigência das normas em fontes oficiais': 'normative',
    'fornecer resultados esperados oficiais e tolerâncias': 'nonblocking_preparation',
    'validação nativa em Excel': 'nonblocking_preparation',
    'liberação automática da próxima atividade depende de auditor autenticado': 'audited_automation',
    'dossiês são candidatos; definitivos exigem critérios aprovados com evidência': 'execution_registration',
    'escolher implementação por caso e autorizar publicação na main': 'approval',
    'rastrear requisito -> implementação -> teste -> evidência por EXEC': 'automation',
    'revisor independente': 'review',
    'homologação e autorização de publicação (pessoa autorizada)': 'approval',
    'guardar o bundle fora do GitHub': 'retention',
    'autorização expressa por branch antes de excluir': 'retention',
    'formal closure requires M01 closed, human review and official EXECs': 'review',
}


def bind_pending_control(module, requirement):
    """Reuse the control that already runs. Do not create another EXEC or control."""
    policy = REMAINDER_POLICY.get(requirement)
    if requirement.startswith('sem checkpoint fixado') or requirement.startswith('vínculo estrutural incompleto'):
        policy = 'execution_registration'
    runner = 'EXEC-000069'
    control = 'tools/m02/m02_run.py:G10_closure' if module == 'G10' else f'tools/program/program_run.py:{module}'
    return {'module': module, 'requirement': requirement, 'control': control,
            'control_exists': True, 'created': False, 'executed_by': runner,
            'policy': policy, 'candidate_exec': POLICY_EXEC.get(policy, runner),
            'execution_status': 'HOLD_EXISTING_CONTROL', 'approval_inferred': False,
            'formal_closure': False, 'canonical_writeback': False}


def result(status, evidence, remaining):
    return {'status': status, 'evidence': evidence, 'remaining': remaining}


def m01_requirements(repo, ledger):
    """Pin each checkpoint to the commit that first recorded the EXEC, so it cannot drift."""
    matrix = []
    for entry in ledger['entries']:
        first = git(repo, 'log', '--reverse', '--format=%H', f"-S\"id\": \"{entry['id']}\"", 'HEAD', '--',
                    'registers')[1].split()
        pin = first[0] if first else None
        ref = entry['checkpoint_ref']
        blob = None
        if pin:
            code, out = git(repo, 'rev-parse', '--verify', '-q', f'{pin}:{ref}', ok=(0, 1, 128))
            blob = out.strip() if code == 0 else None
        check = entry.get('formal_closure_check', {})
        matrix.append({'id': entry['id'], 'activity': entry['activity'], 'implementation_commit': entry.get('commit'),
                       'recorded_in_commit': pin, 'checkpoint_ref': ref, 'checkpoint_blob': blob,
                       'criteria': check.get('criteria', [])})
    unpinned = [r['id'] for r in matrix if not r['checkpoint_blob']]
    pending = sum(c['status'] != 'APROVADO' for r in matrix for c in r['criteria'])
    return matrix, result('HOLD', {'executions': len(matrix), 'pinned': len(matrix) - len(unpinned),
                                   'criteria_not_approved': pending},
                          [f'sem checkpoint fixado: {unpinned}'] * bool(unpinned)
                          + ['comparação semântica de escopo e requisitos originais (revisão humana)'])


def m03_absorption(direct, planned):
    matrix, broken = [], []
    for successor, originals in ABSORPTION.items():
        sid = exec_id(successor)
        declared = set(planned.get(sid, {}).get('merged_from', []))
        criteria = planned.get(sid, {}).get('formal_closure_check', {}).get('criteria', [])
        for number in originals:
            oid = exec_id(number)
            item = planned.get(oid)
            row = {'original': oid, 'successor': sid, 'original_found': bool(item or oid in direct),
                   'declared_by_successor': oid in declared,
                   'recorded_successor': (item or {}).get('merger', {}).get('successor'),
                   'inherited_criterion': any(oid in c.get('evidence', []) or oid in c.get('description', '')
                                              for c in criteria),
                   'semantic_absorption': 'PENDING_REVIEW'}
            matrix.append(row)
            if not (row['original_found'] and row['declared_by_successor'] and row['recorded_successor'] == sid):
                broken.append(oid)
    return matrix, result('HOLD', {'originals': len(matrix), 'structurally_linked': len(matrix) - len(broken)},
                          [f'vínculo estrutural incompleto: {broken}'] * bool(broken)
                          + ['comparar requisito a requisito; MERGED não comprova absorção'])


def m04_governance(plan):
    workflows = sorted((ROOT / '.github' / 'workflows').glob('*.yml'))
    unpinned, writers = [], []
    for path in workflows:
        text = path.read_text(encoding='utf-8')
        unpinned += [f'{path.name}:{ref}' for ref in re.findall(r'uses:\s*(\S+)', text)
                     if not re.search(r'@[0-9a-f]{40}$', ref) and not any(ref == './.github/workflows/' + w.name for w in workflows)]
        if re.search(r'^\s*[\w-]+:\s*write\s*$', text, re.M):
            writers.append(path.name)
    missing = [p['id'] for p in plan['pilots'] if not p.get('contract_ref')]
    owners = any((ROOT / p).is_file() for p in ('CODEOWNERS', '.github/CODEOWNERS', 'docs/CODEOWNERS'))
    return result('HOLD', {'policies': sorted(plan['policies']), 'pilots_without_contract': len(missing),
                           'unpinned_actions': unpinned, 'workflows_with_write': writers, 'codeowners': owners},
                  ['vincular contrato a cada piloto', 'homologar contratos de governança (pessoa autorizada)',
                   'proteger a main (configuração do GitHub)'])


def m05_identity(plan):
    def repeated(items):
        return sorted(k for k, n in Counter(i['id'] for i in items).items() if n > 1)
    licences = [n for n in ('LICENSE', 'LICENSE.md', 'COPYING') if (ROOT / n).is_file()]
    duplicated = repeated(plan['pilots']) + repeated(plan['activities'])
    return result('FAIL' if duplicated else 'HOLD',
                  {'pilots': len(plan['pilots']), 'activities': len(plan['activities']),
                   'duplicated_ids': duplicated, 'licence_files': licences},
                  ['definir a licença (decisão do titular)', 'verificar vigência das normas em fontes oficiais'])


def run_module(arguments, cwd):
    env = {'PATH': os.environ['PATH'], 'HOME': os.environ.get('HOME', '/tmp'), 'PYTHONDONTWRITEBYTECODE': '1'}
    done = subprocess.run([sys.executable, *arguments], cwd=cwd, capture_output=True, text=True,
                          env=env, timeout=600)
    found = re.search(r'Ran (\d+) tests', done.stderr)
    return {'command': ' '.join(arguments), 'returncode': done.returncode,
            'tests': int(found.group(1)) if found else None}


def m06_functional(fixture_tree):
    runs = [run_module(['-m', 'unittest', 'discover', '-s', 'tests'], ROOT),
            run_module(['-m', 'unittest', 'discover', '-s', 'tools/m02'], ROOT),
            run_module(['-m', 'unittest', 'discover', '-s', 'tests', '-p', 'normalizacao_*.py'], fixture_tree / 'efx')]
    failed = any(r['returncode'] or not r['tests'] for r in runs)
    return result('FAIL' if failed else 'HOLD', {'runs': runs},
                  ['fornecer resultados esperados oficiais e tolerâncias', 'validação nativa em Excel'])


def m07_integrity():
    runs = [run_module(['-m', name], ROOT) for name in
            ('validators.validate_registers', 'validators.inventory_checkpoints',
             'validators.lab_activity_mapping', 'tools.execution.orchestrator')]
    failed = any(r['returncode'] for r in runs)
    return result('FAIL' if failed else 'PASS_CANDIDATE', {'runs': runs},
                  ['liberação automática da próxima atividade depende de auditor autenticado'])


def m08_dossiers(output, direct, planned, ledger_version, commit):
    folder = output / 'dossiers'
    folder.mkdir()
    gaps = Counter()
    expected = sorted(set(direct) | set(planned) | {exec_id(n) for n in range(1, 98)})
    for key in expected:
        entry, item = direct.get(key, {}), planned.get(key, {})
        check = entry.get('formal_closure_check') or item.get('formal_closure_check') or {}
        values = {
            'identification': {'id': key, 'activity': item.get('activity') or entry.get('activity'),
                               'status': item.get('status') or entry.get('status')},
            'scope': item.get('scope') or item.get('subactivities') or entry.get('activity'),
            'dependencies': item.get('dependencies'),
            'implementation': entry.get('commit') or item.get('implementation_checkpoint'),
            'validation': entry.get('historical_reconciliation') or item.get('completion_review'),
            'evidence': item.get('evidence') or entry.get('checkpoint_ref'),
            'reservations': [c for c in check.get('criteria', []) if c['status'] != 'APROVADO'],
            'closure': {'formal': False, 'recorded': check.get('status', 'PENDENTE_VALIDACAO')},
            'provenance': {'ledger_version': ledger_version, 'commit': commit},
        }
        lines = [f'# Dossiê candidato — {key}', '']
        for field in FIELDS:
            value = values[field]
            if value in (None, [], {}):
                gaps[field] += 1
                value = 'NÃO REGISTRADO'
            lines += [f'## {field}', '', '```json', json.dumps(value, ensure_ascii=False, indent=1), '```', '']
        (folder / f'{key}.md').write_text('\n'.join(lines), encoding='utf-8')
    absent = [exec_id(n) for n in range(1, 1 + max(int(k.split('-')[-1]) for k in expected)) if exec_id(n) not in direct and exec_id(n) not in planned]
    return result('HOLD', {'dossiers': len(expected), 'fields_not_recorded': dict(gaps), 'without_any_record': absent},
                  ['dossiês são candidatos; definitivos exigem critérios aprovados com evidência'])


def m09_consolidation(mirror, branches, rows):
    merges = {}
    for name, sha in branches.items():
        if name == 'ChuchuBeleza':
            continue
        code, out = git(mirror, 'merge-tree', '--write-tree', '--name-only', '--no-messages',
                        branches['ChuchuBeleza'], sha, ok=(0, 1, 128))
        lines = out.split('\n')
        merges[name] = {'result': {0: 'CLEAN', 1: 'CONFLICT'}.get(code, 'UNRELATED_OR_ERROR'),
                        'conflicts': [l for l in lines[1:] if l] if code == 1 else []}
    pending = [r for r in rows if r['classification'] in ('INCORPORATE', 'HOLD') and r['branch'] != 'ChuchuBeleza']
    plan = {'target_commit': branches['ChuchuBeleza'], 'merge_simulation': merges, 'pending_rows': pending,
            'applied': False}
    return plan, result('HOLD', {'occurrences_to_decide': len(pending),
                                 'unique_contents': len({r['blob_sha'] for r in pending}),
                                 'branches_with_conflict': [n for n, m in merges.items() if m['result'] != 'CLEAN']},
                        ['escolher implementação por caso e autorizar publicação na main'])


def reconcile_candidate_renames(registered, tree, expected):
    """Recognize only explicitly expected, unambiguous, content-identical moves."""
    removed = set(registered) - set(tree)
    added = set(tree) - set(registered)
    moves = {}
    for old, new in sorted(expected.items()):
        if old not in removed or new not in added:
            continue
        oid = registered[old]
        if tree[new] != oid:
            continue
        if sum(registered[p] == oid for p in removed) != 1:
            continue
        if sum(tree[p] == oid for p in added) != 1:
            continue
        moves[old] = new
    aligned = {moves.get(p, p): oid for p, oid in registered.items()}
    return aligned, moves


def historical_inventory_check(repo, historical, work):
    """Compare the immutable historical tree with both recorded inventories."""
    actual = inventory(repo, historical['commit'])
    def blobs(rows):
        pairs = [(row['path'], row['sha']) for row in rows if row['type'] == 'blob']
        if len(dict(pairs)) != len(pairs):
            raise ValueError('DUPLICATE_HISTORICAL_PATH')
        return dict(pairs)
    expected = blobs(historical['entries'])
    observed = blobs(actual['entries'])
    registered = {row['path']: row['blob_sha'] for row in work['artifacts']}
    if (historical['truncated'] or historical['commit'] != work['source_commit']
            or expected != observed or expected != registered
            or len(registered) != len(work['artifacts'])):
        raise ValueError('HISTORICAL_OBJECT_MISMATCH')
    return {'commit': actual['commit'], 'tree': actual['tree'],
            'blob_count': actual['blob_count'],
            'tree_listing_sha256': actual['tree_listing_sha256']}


def historical_baseline():
    """The inventory pair recorded before the operational sync replaced it."""
    from tools.efx.historical_scope import BASELINE
    return tuple(json.loads(git(ROOT, 'show', f'{BASELINE}:{path}')[1])
                 for path in ('MAIN-INVENTORY.json', WORK))


def module_trace(review, head, source, drift, population, files):
    """Check independently signed per-EXEC trace rows against the current tree."""
    proof = review.get('m10', {})
    rows = proof.get('traces', [])
    if (not population or review.get('source_commit') != head or proof.get('candidate') != source
            or proof.get('accepted_drift') != drift or not isinstance(rows, list)
            or len(rows) != len(population) or {r['execution'] for r in rows} != set(population)):
        return False
    for r in rows:
        implementation, test = r.get('implementation'), r.get('test')
        if (not str(r.get('requirement') or '').strip() or implementation not in files
                or test not in files or not Path(test).name.startswith('test_')
                or implementation == test or r.get('outcome') != 'PASS'
                or r.get('implementation_blob') != files[implementation]
                or r.get('test_blob') != files[test]
                or not re.fullmatch('[0-9a-f]{64}', r.get('evidence_sha256', ''))):
            return False
    return True


def m10_bidirectional(mirror, branches, direct, planned, head, review=None):
    source = CANDIDATE_COMMIT
    historical, work = historical_baseline()
    if historical['truncated'] or historical['commit'] != work['source_commit']:
        raise ValueError('REGISTER_SNAPSHOT_MISMATCH')
    historical_evidence = historical_inventory_check(mirror, historical, work)
    candidate_evidence = inventory(mirror, source)
    baseline = {x['path']: x['sha'] for x in historical['entries'] if x['type'] == 'blob'}
    tree = {}
    for line in git(mirror, 'ls-tree', '-r', '-z', source)[1].split('\0'):
        if line:
            meta, path = line.split('\t', 1)
            tree[path] = meta.split()[2]
    registered = {a['path']: a['blob_sha'] for a in work['artifacts']}
    expected_renames = {'div/manifest.js': 'div/manifest.json',
                        'teste/Index.html': 'teste/index-legado.html'}
    aligned, renames = reconcile_candidate_renames(registered, tree, expected_renames)
    missing_file = sorted(p for p in aligned if tree.get(p) != aligned[p])
    missing_record = sorted(p for p in tree if p not in aligned)
    edges = extract(ROOT, head)['edges']
    tests = {a for a, _ in edges if a.startswith('tests/')}
    covered = {b for a, b in edges if a in tests}
    modules = sorted(str(p.relative_to(ROOT)) for d in ('validators', 'tools/execution')
                     for p in (ROOT / d).glob('*.py') if p.name != '__init__.py')
    untested = [m for m in modules if m not in covered]
    drift = sorted(p for p in set(tree) | set(aligned) if tree.get(p) != aligned.get(p))
    broken = baseline != registered or len(registered) != len(work['artifacts']) or set(tree) != set(aligned) or renames != expected_renames
    # Explicit candidate differences remain on HOLD. Any further change fails.
    expected_drift = ACCEPTED_DRIFT
    if {p: tree.get(p) for p in drift} != expected_drift:
        broken = True
    population = sorted(set(direct) | set(planned))
    files = {}
    for entry in filter(None, git(ROOT, 'ls-tree', '-r', '-z', head)[1].split(chr(0))):
        meta, path = entry.split(chr(9), 1)
        mode, kind, oid = meta.split()
        if kind == 'blob' and mode in ('100644', '100755'):
            files[path] = oid
    trace_ok = module_trace(review or {}, head, source, expected_drift, population, files)
    remaining = []
    if not trace_ok:
        remaining.append('rastrear requisito -> implementação -> teste -> evidência por EXEC')
    if not review:
        remaining.append('revisor independente')
    if untested:
        remaining.append('módulos sem teste importador')
    return result('FAIL' if broken else 'HOLD' if remaining else 'PASS_CANDIDATE',
                  {'trace_verified': trace_ok, 'required_executions': population,
                   'drift_to_review': expected_drift, 'register_to_artifact_errors': missing_file[:50], 'artifact_to_register_errors': missing_record[:50],
                   'historical_object_evidence': historical_evidence, 'candidate_tree': candidate_evidence['tree'], 'candidate_commit': source, 'candidate_drift': drift, 'candidate_renames': renames, 'historical_match': baseline == registered, 'modules_without_importing_test': untested,
                   'executions_in_ledger_or_plan': len(set(direct) | set(planned))},
                  remaining)


def m12_retirement(mirror, branches, rows, backup):
    main_objects = set(git(mirror, 'rev-list', '--objects', '--no-object-names', branches['ChuchuBeleza'])[1].split())
    report = {}
    for name, sha in branches.items():
        if name == 'ChuchuBeleza':
            continue
        blobs = {r['blob_sha'] for r in rows if r['branch'] == name}
        report[name] = {'exclusive_blobs': len(blobs - main_objects),
                        'exclusive_commits': int(git(mirror, 'rev-list', '--count', f"{branches['ChuchuBeleza']}..{sha}")[1]),
                        'in_restored_backup': backup['branches'].get('refs/heads/' + name) == sha,
                        'eligible_for_deletion': False}
    return report, result('HOLD', {'branches': report, 'bundle_sha256': backup['sha256']},
                          ['guardar o bundle fora do GitHub', 'autorização expressa por branch antes de excluir'])


def automation_inventory(root):
    """Inventory tracked Python controls and workflow definitions without executing them."""
    import ast
    root = Path(root)
    paths = git(root, 'ls-files', '-z')[1].split('\0')
    rows = []
    for name in sorted(set(paths)):
        if not name or not (name.startswith(('tools/', 'validators/', 'tests/', '.github/workflows/'))):
            continue
        path = root / name
        if path.is_symlink() or not path.is_file():
            continue
        if path.suffix not in ('.py', '.rb', '.yml', '.yaml'):
            continue
        raw = path.read_bytes()
        row = {'path': name, 'sha256': hashlib.sha256(raw).hexdigest(),
               'kind': 'workflow' if name.startswith('.github/workflows/') else ('ruby' if path.suffix == '.rb' else 'python')}
        if path.suffix == '.py':
            try:
                tree = ast.parse(raw, filename=name)
                row['functions'] = sorted(n.name for n in ast.walk(tree)
                                          if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)))
                row['syntax'] = 'PASS'
            except SyntaxError:
                row['syntax'] = 'FAIL'
        rows.append(row)
    return {'controls': rows, 'count': len(rows), 'scope': 'TRACKED_CONTROL_FILES',
            'functional_coverage_inferred': False}


CAPABILITIES = (
    ('AUT-A01','A','diagnostic','history_objects'),
    ('AUT-A02','A','diagnostic','artifact-register-reconciliation'),
    ('AUT-A03','A','diagnostic','unregistered_candidates'),
    ('AUT-A04','A','diagnostic','registered_not_in_candidate'),
    ('AUT-A05','A','diagnostic','ALL_TRACKED_TREE_ENTRIES'),
    ('AUT-A06','A','diagnostic',"if len(matches)>1 else 'EXACT'"),
    ('AUT-A07','A','diagnostic','orphan_files'),
    ('AUT-A08','A','diagnostic','obsolete_artifact'),
    ('AUT-A09','A','diagnostic','REVIEW_NAMING_POLICY'),
    ('AUT-A10','A','diagnostic','ci-impact-plan.json'),
    ('AUT-B01','B','diagnostic','def census(remote'),
    ('AUT-B02','B','diagnostic','--left-right'),
    ('AUT-B03','B','diagnostic','patch_equivalent_candidates'),
    ('AUT-B04','B','diagnostic','semantic_equivalence_verified'),
    ('AUT-B05','B','diagnostic','ancestry_verified'),
    ('AUT-B06','B','diagnostic','def addition_scope'),
    ('AUT-B07','B','corrective','def stage_additions'),
    ('AUT-B08','B','diagnostic','zip_candidate_inputs.json'),
    ('AUT-B09','B','diagnostic','def reconcile(source, tree, census, commit)'),
    ('AUT-B10','B','certifying','deletion_authorized'),
    ('AUT-C01','C','diagnostic','completion_plan'),
    ('AUT-C02','C','diagnostic','computed_open'),
    ('AUT-C03','C','diagnostic','def history(repo)'),
    ('AUT-C04','C','diagnostic','HOLD_NO_EXPLICIT_REFERENCE'),
    ('AUT-C05','C','diagnostic','semantic_activity_dedup'),
    ('AUT-C06','C','corrective','new_activity_policy'),
    ('AUT-C07','C','diagnostic','candidate_closure_criteria'),
    ('AUT-C08','C','diagnostic','DIAGNOSTIC_PASS_NOT_CLOSED'),
    ('AUT-C09','C','diagnostic','EXEC_SPECIFIC_FUNCTIONAL_EVIDENCE_UNVERIFIED'),
    ('AUT-C10','C','diagnostic','weighted_progress'),
    ('AUT-D01','D','diagnostic','def resolve_dependency_impact'),
    ('AUT-D02','D','diagnostic','ast.Import'),
    ('AUT-D03','D','diagnostic','importlib'),
    ('AUT-D04','D','corrective','deterministic_reference_repair'),
    ('AUT-D05','D','diagnostic','cycle_or_blocked'),
    ('AUT-D06','D','diagnostic','HOLD_MAIN_ISOLATION'),
    ('AUT-D07','D','diagnostic','aut03-architecture-inventory'),
    ('AUT-D08','D','certifying','transitive_certification'),
    ('AUT-E01','E','diagnostic','def pilot_contracts'),
    ('AUT-E02','E','diagnostic','pilot_artifact_link'),
    ('AUT-E03','E','diagnostic','def pilot_contracts'),
    ('AUT-E04','E','diagnostic','normative_mapping'),
    ('AUT-E05','E','diagnostic','pilot_test_link'),
    ('AUT-E06','E','diagnostic','pilot_validator_link'),
    ('AUT-E07','E','diagnostic','def m08_dossiers'),
    ('AUT-E08','E','certifying','pilot_functional_certification'),
    ('AUT-E09','E','diagnostic','without_any_record'),
    ('AUT-E10','E','diagnostic','implementation_without_requirement'),
    ('AUT-F01','F','diagnostic','unittest'),
    ('AUT-F02','F','diagnostic','functional_runs'),
    ('AUT-F03','F','diagnostic','coverage_drop'),
    ('AUT-F04','F','diagnostic','unittest.skip'),
    ('AUT-F05','F','diagnostic','def tests_naming'),
    ('AUT-F06','F','diagnostic','end_to_end_suite'),
    ('AUT-F07','F','diagnostic','module_integration_suite'),
    ('AUT-F08','F','diagnostic','expected-results'),
    ('AUT-F09','F','diagnostic','normalizacao_'),
    ('AUT-F10','F','certifying','implanted_functionality_certified'),
    ('AUT-G01','G','diagnostic','register-reconciliation-input'),
    ('AUT-G02','G','diagnostic','$schema'),
    ('AUT-G03','G','diagnostic','register-reconciliation'),
    ('AUT-G04','G','diagnostic','HOLD_CANONICAL_TRANSACTION'),
    ('AUT-G05','G','corrective','CANDIDATE_REPLACEMENT_REVIEW'),
    ('AUT-G06','G','corrective','publication_authorized'),
    ('AUT-G07','G','diagnostic','register_version'),
    ('AUT-G08','G','diagnostic','def active_ledger_identity'),
    ('AUT-G09','G','diagnostic','rollback'),
    ('AUT-G10','G','certifying','post_update_audit'),
    ('AUT-H01','H','diagnostic','EFX workflow policy'),
    ('AUT-H02','H','diagnostic','validate_workflows.rb'),
    ('AUT-H03','H','diagnostic','POLICY_RECONCILIATION_REQUIRED'),
    ('AUT-H04','H','diagnostic','ruleset'),
    ('AUT-H05','H','certifying','EFX_APPROVAL_TOKEN'),
    ('AUT-H06','H','diagnostic','ORCHESTRATOR_RC'),
    ('AUT-H07','H','certifying','formal_closure'),
    ('AUT-H08','H','certifying','module_certification'),
    ('AUT-H09','H','certifying','global_platform_certification'),
    ('AUT-H10','H','diagnostic','def backup('),
    ('AUT-I01','I','diagnostic','source_commit'),
    ('AUT-I02','I','diagnostic','GITHUB_RUN_ID'),
    ('AUT-I03','I','diagnostic','BASE_SHA'),
    ('AUT-I04','I','diagnostic','regression'),
    ('AUT-I05','I','diagnostic','pending_inventory'),
    ('AUT-I06','I','diagnostic','completeness_indicator'),
    ('AUT-I07','I','diagnostic','Manifest mismatch'),
    ('AUT-I08','I','diagnostic','handoff'),
    ('AUT-I09','I','diagnostic','exec_stagnation'),
    ('AUT-I10','I','diagnostic','central-result.json'),
)


def capability_reconciliation(root, controls):
    """Match proposed capabilities to existing control text. A token is not a certification."""
    root = Path(root)
    texts = []
    for row in controls['controls']:
        path = root / row['path']
        if path.is_symlink() or not path.is_file():
            continue
        try:
            text = path.read_text(encoding='utf-8')
        except UnicodeError:
            continue
        start = text.find('CAPABILITIES = (')
        end = text.find('def capability_reconciliation')
        if start != -1 and end > start:
            text = text[:start] + text[end:]
        texts.append((row['path'], text))
    rows = []
    for identifier, group, layer, probe in CAPABILITIES:
        hits = [path for path, text in texts if probe in text and not Path(path).name.startswith('test_')]
        tests = [path for path, text in texts if probe in text and Path(path).name.startswith('test_')]
        status = 'IMPLEMENTATION_TOKEN' if hits else 'TEST_ONLY' if tests else 'NOT_FOUND'
        rows.append({'id': identifier, 'group': group, 'layer': layer, 'probe': probe,
                     'status': status, 'implementation_paths': hits[:8], 'test_paths': tests[:8],
                     'functional': False, 'corrective_applied': False, 'certified': False})
    if len(rows) != 88 or len({row['id'] for row in rows}) != 88:
        raise ValueError('CAPABILITY_CATALOG_INVALID')
    counts = Counter(row['status'] for row in rows)
    return {'scope': 'TRACKED_CONTROL_FILES', 'catalog': 88,
            'counts': dict(counts), 'rows': rows,
            'functional_coverage_inferred': False, 'corrective_applied': False,
            'certified': False, 'formal_closure': False, 'canonical_writeback': False}


def aut03_inventory(root, controls):
    """Discovery only: reuse the control inventory and inspect the complete tracked tree."""
    import ast
    root = Path(root)
    entries = git(root, 'ls-tree', '-r', '-z', 'HEAD')[1].split('\0')
    components, interfaces, contracts, names = [], [], [], []
    control_paths = {row['path'] for row in controls['controls']}
    for entry in entries:
        if not entry:
            continue
        meta, name = entry.split('\t', 1)
        mode, kind, oid = meta.split()
        path = root / name
        components.append({'path': name, 'mode': mode, 'kind': kind, 'git_oid': oid,
                           'component': name.split('/')[0], 'existing_control': name in control_paths})
        if any(c.isspace() for c in name) or name != name.lower():
            names.append({'path': name, 'status': 'REVIEW_NAMING_POLICY'})
        if kind != 'blob' or mode == '120000' or path.is_symlink() or not path.is_file():
            continue
        if path.suffix == '.py':
            try:
                tree = ast.parse(path.read_bytes(), filename=name)
            except (SyntaxError, ValueError):
                interfaces.append({'path': name, 'status': 'PARSE_ERROR'})
                continue
            for node in tree.body:
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    interfaces.append({'path': name, 'symbol': node.name,
                                       'signature': ast.unparse(node.args),
                                       'returns': ast.unparse(node.returns) if node.returns else None})
        if path.suffix == '.json' and any(t in name.lower() for t in ('schema', 'contract')):
            try:
                doc = json.loads(path.read_bytes())
                contracts.append({'path': name, 'status': 'PARSED',
                                  'schema_id': doc.get('$id') if isinstance(doc, dict) else None,
                                  'dialect': doc.get('$schema') if isinstance(doc, dict) else None})
            except (ValueError, UnicodeError):
                contracts.append({'path': name, 'status': 'PARSE_ERROR'})
    return {'source_commit': git(root, 'rev-parse', 'HEAD')[1].strip(),
            'scope': 'ALL_TRACKED_TREE_ENTRIES', 'components': components,
            'interfaces': interfaces, 'contracts': contracts, 'naming_observations': names,
            'existing_control_count': len(control_paths),
            'activities': {'AUT-03.01': 'INVENTORY_CANDIDATE',
                           'AUT-03.02': 'STATIC_PYTHON_DISCOVERY_ONLY',
                           'AUT-03.03': 'JSON_CONTRACT_DISCOVERY_ONLY',
                           'AUT-03.04': 'POLICY_RECONCILIATION_REQUIRED',
                           'AUT-03.05': 'COMPATIBILITY_EVIDENCE_REQUIRED'},
            'formal_closure': False, 'canonical_writeback': False}


def automation_traceability(root, ledger):
    """Discover explicit AUT/EXEC references across tracked textual artifacts."""
    import re
    from collections import defaultdict
    root = Path(root)
    refs = defaultdict(set)
    skipped = []
    suffixes = {'.json','.md','.py','.yml','.yaml','.toml','.sql','.js','.ts','.rb'}
    for name in git(root,'ls-files','-z')[1].split(chr(0)):
        if not name:
            continue
        path = root / name
        if path.suffix.lower() not in suffixes or path.is_symlink() or not path.is_file():
            continue
        if path.stat().st_size > 4*1024*1024:
            skipped.append(name)
            continue
        try:
            content = path.read_text(encoding='utf-8')
        except UnicodeError:
            skipped.append(name)
            continue
        for ref in set(re.findall(r'\b(?:AUT-\d{2}(?:\.\d{2})?|EXEC-\d{2,})\b',content)):
            refs[ref].add(name)
        if name.startswith('.github/workflows/'):
            for number in re.findall(r'(?i)(?<![a-z0-9])exec_(\d{6})(?![a-z0-9])',content):
                refs['EXEC-' + number].add(name)
    groups = []
    for number in range(1,23):
        key = f'AUT-{number:02d}'
        paths = sorted(set().union(*(v for k,v in refs.items() if k==key or k.startswith(key+'.'))))
        groups.append({'aut':key,'reference_paths':paths,
                       'status':'REFERENCE_DISCOVERED' if paths else 'HOLD_NO_EXPLICIT_REFERENCE',
                       'implementation_verified':False})
    return {'source_commit':git(root,'rev-parse','HEAD')[1].strip(),
            'ledger_version':ledger['version'],'groups':groups,
            'references':{k:sorted(v) for k,v in sorted(refs.items())},
            'skipped_paths':sorted(skipped),'formal_closure':False,
            'canonical_writeback':False}


def evidence_fingerprint_audit(root):
    """Reuse canonical fingerprint validation; do not invent missing dependencies."""
    from validators.dependency_fingerprints import fingerprint, detect_changes
    root = Path(root)
    register = json.loads((root/'registers/work-status/r.w.artifact-work-status.register.json').read_text())
    rows = []
    for artifact in register['artifacts']:
        for stage in register['stages']:
            stored = artifact.get('stage_fingerprints',{}).get(stage)
            dependencies = artifact.get('stage_dependencies',{}).get(stage)
            status = 'HOLD_MISSING_FINGERPRINT' if not stored else 'HOLD_MISSING_DEPENDENCY_MANIFEST'
            if stored and dependencies:
                try:
                    detect_changes({},dependencies)
                    status = ('MATCH_CANDIDATE' if fingerprint(stage,dependencies)==stored
                              else 'HOLD_FINGERPRINT_MISMATCH')
                except (ValueError,TypeError):
                    status = 'HOLD_INVALID_DEPENDENCIES'
            rows.append({'path':artifact['path'],'blob_sha':artifact['blob_sha'],
                         'stage':stage,'status':status,'reuse_authorized':False})
    from collections import Counter
    return {'register_version':register['version'],'rows':rows,
            'counts':dict(Counter(r['status'] for r in rows)),
            'validator':'validators/dependency_fingerprints.py',
            'current_dependencies_verified':False,'canonical_writeback':False}


def ci_workflow_inventory(root):
    """Inventory existing workflows before introducing new execution paths."""
    from validators.dependency_fingerprints import fingerprint_file
    from collections import defaultdict
    root = Path(root)
    rows, groups = [], defaultdict(list)
    for name in git(root,'ls-files','-z','--','.github/workflows')[1].split(chr(0)):
        if not name or Path(name).suffix not in ('.yml','.yaml'):
            continue
        path = root/name
        if path.is_symlink() or not path.is_file():
            continue
        digest = fingerprint_file(path)
        groups[digest].append(name)
        lines = path.read_text(encoding='utf-8').splitlines()
        rows.append({'path':name,'sha256':digest,
                     'display_name':next((l.partition(':')[2].strip() for l in lines if l.startswith('name:')),None),
                     'uses_cache_hint':any('actions/cache' in l for l in lines),
                     'concurrency_hint':any(l.startswith('concurrency:') for l in lines),
                     'matrix_hint':any(l.strip().startswith('matrix:') for l in lines),
                     'reusable_workflow_hint':any(l.strip().startswith('workflow_call:') for l in lines)})
    return {'source_commit':git(root,'rev-parse','HEAD')[1].strip(),
            'workflows':rows,'workflow_count':len(rows),
            'identical_content_groups':[sorted(v) for v in groups.values() if len(v)>1],
            'mode':'STATIC_DISCOVERY_ONLY','semantic_equivalence_verified':False,
            'canonical_writeback':False}


def reconcile_controls(root, ledger):
    """Reuse canonical guarded proposals; never infer approval or publish changes."""
    from tools.execution.orchestrator import (
        reconciliation_diagnostics, register_candidates,
        materialize_candidate_batch, stage_candidate_batch)
    plans = [entry['completion_plan'] for entry in ledger['entries']
             if entry.get('completion_plan', {}).get('items')]
    if not plans:
        raise ValueError('MISSING_ACTIVE_PLAN')
    plan = plans[-1]
    diagnostics = reconciliation_diagnostics(ledger, plan)
    proposals = register_candidates(root, ledger, plan, diagnostics)
    batch = materialize_candidate_batch(root, proposals)
    staged = stage_candidate_batch(root, batch)
    # Re-derive from the same canonical inputs before accepting candidate evidence.
    replay = register_candidates(root, ledger, plan,
                                 reconciliation_diagnostics(ledger, plan))
    if replay != proposals or materialize_candidate_batch(root, replay) != batch:
        raise ValueError('NONDETERMINISTIC_RECONCILIATION')
    if staged['replay_operation_count'] != 0:
        raise ValueError('NON_IDEMPOTENT_RECONCILIATION')
    return {'diagnostics': diagnostics, 'proposals': proposals,
            'source_commit': git(root, 'rev-parse', 'HEAD')[1].strip(),
            'ledger_version': ledger['version'],
            'materialized_candidates': batch,
            'staging': staged, 'publication': 'DISABLED',
            'approval_inferred': False}


def kernel_integration_inventory(root):
    """Discover tracked integrity interfaces without assuming semantic compatibility."""
    from validators.dependency_fingerprints import fingerprint_file
    root = Path(root)
    rows = []
    for name in git(root, 'ls-files', '-z')[1].split(chr(0)):
        if not name:
            continue
        path = root / name
        if path.is_symlink() or not path.is_file():
            continue
        lower = name.lower()
        roles = []
        if 'kernel' in lower or 'integrity' in lower:
            roles.append('INTEGRITY_CANDIDATE')
        if lower.startswith('validators/'):
            roles.append('VALIDATOR')
        if 'orchestrator' in lower:
            roles.append('ORCHESTRATOR')
        if lower.startswith('.github/workflows/'):
            roles.append('WORKFLOW')
        if name in (LEDGER, WORK, PLAN):
            roles.append('CANONICAL_INPUT')
        if roles:
            rows.append({'path':name,'roles':roles,'sha256':fingerprint_file(path),
                         'interface_verified':False})
    return {'source_commit':git(root,'rev-parse','HEAD')[1].strip(),
            'interfaces':rows,'counts':dict(Counter(role for row in rows for role in row['roles'])),
            'status':'HOLD_INTERFACE_QUALIFICATION','required_execution':'FULL',
            'canonical_writeback':False,'formal_closure':False}


def epic_inventory(markdown, planned, tracked):
    """Check the draft #5 census, never promote a path match to acceptance."""
    expected = {f'AUT-{n:02}.{i:02}' for n in range(1,23)
                for i in range(1, 6 if n <= 20 else 11)}
    seen, states, errors = set(), Counter(), []
    for line in markdown.splitlines():
        if not line.startswith('| AUT-'):
            continue
        cells = [v.strip() for v in line.strip('|').split('|')]
        if len(cells) != 5:
            errors.append('MALFORMED_ROW')
            continue
        key, description, eid, path, state = cells
        if key in seen or key not in expected or not description:
            errors.append('INVALID_OR_DUPLICATE_ID')
        seen.add(key)
        states[state] += 1
        frozen = key.startswith('AUT-22.') or key == 'AUT-21.03'
        if frozen and state != 'HOLD_POLICY' or key == 'AUT-21.08' and state != 'HOLD_AUTHORIZATION':
            errors.append('UNAUTHORIZED_BRANCH_OPERATION')
        if state == 'REVIEW':
            if eid not in planned or planned[eid]['status'] == 'MERGED' or path not in tracked:
                errors.append('INVALID_CANDIDATE_LINK')
        elif state not in ('HOLD_POLICY','HOLD_AUTHORIZATION','HOLD_MAPPING') or (eid,path) != ('-','-'):
            errors.append('INVALID_DISPOSITION')
    return {'total':len(seen),'status':dict(states),'errors':sorted(set(errors)),
            'missing':sorted(expected-seen),'implementation_verified':False}


def identifier_links(master, known):
    """Candidate links from other identifiers to existing EXECs. Not certification."""
    errors = []

    def check(namespace, row):
        rid = row.get('id')
        refs = row.get('execution_refs') or []
        owner = row.get('owner')
        if not refs or owner not in refs or len(refs) != len(set(refs)):
            errors.append(f'OWNER_NOT_IN_REFS:{namespace}:{rid}')
        if any(ref not in known for ref in refs):
            errors.append(f'UNKNOWN_EXEC:{namespace}:{rid}')
        if row.get('certified') or row.get('formal_closure'):
            errors.append(f'PREMATURE_CERTIFICATION:{namespace}:{rid}')

    for row in master.get('activities', []):
        check('FRONT', row)
        if row.get('link_status') != 'CANDIDATE':
            errors.append('UNMARKED_FRONT:' + row.get('id', ''))
    recon = master.get('identifier_reconciliation') or {}
    if recon.get('status') != 'CANDIDATE' or recon.get('certified') or recon.get('formal_closure'):
        errors.append('PREMATURE_RECONCILIATION')
    for namespace, rows in sorted(recon.get('links', {}).items()):
        seen = set()
        for row in rows:
            if row.get('id') in seen:
                errors.append(f'DUPLICATE_LINK:{namespace}:{row.get("id")}')
            seen.add(row.get('id'))
            check(namespace, row)
    return {'errors': errors, 'certified': False, 'formal_closure': False,
            'fronts': len(master.get('activities', [])),
            'groups': {key: len(rows) for key, rows in sorted(recon.get('links', {}).items())}}


def policy_inventory(root, ledger):
    """EXEC-000094. Measure the checked-out tree without running any discovered code."""
    from tools.efx.executors import EXECUTORS, OPEN
    from tools.execution.orchestrator import candidate_closure_criteria, dependency_diagnostics, reconciliation_diagnostics
    from validators.register_versions import latest
    from validators.validate_registers import pilot_relationship_diagnostics, validate_execution_closure
    root = Path(root)
    def read(name):
        return json.loads((root/name).read_bytes())
    master, work = read(PLAN), read(WORK)
    rec = read('registers/r.r.register-reconciliation.register.json')
    matrix_path = latest(root, 'normative-matrix').relative_to(root).as_posix()
    norms = read(matrix_path)['pilots']
    direct, planned = rows_by_id(ledger)
    plan = [e['completion_plan'] for e in ledger['entries'] if e.get('completion_plan',{}).get('items')][-1]
    active = {k:v for k,v in planned.items() if v['status'] in OPEN}
    known = set(direct) | set(planned)
    links = identifier_links(master, known)
    counts = reconciliation_diagnostics(ledger, plan)
    deps = dependency_diagnostics(ledger, plan)
    criteria = candidate_closure_criteria(ledger, plan)
    states = Counter()
    for key,row in active.items():
        check = row.get('formal_closure_check') or direct.get(key,{}).get('formal_closure_check',{})
        states.update(c.get('status','UNKNOWN') for c in check.get('criteria',[]))
    controls = automation_inventory(root)['controls']
    trace = automation_traceability(root, ledger)
    wf = ci_workflow_inventory(root)
    jobs = {}
    for file in wf['workflows']:
        body = (root/file['path']).read_text()
        for number,execution in re.findall(r'(?m)^    name: JOB_(\d{3})-EXEC_(\d{6})_',body):
            if number in jobs:
                raise ValueError('DUPLICATE_JOB')
            jobs[number] = 'EXEC-' + execution
    paths = set(git(root,'ls-files','-z')[1].split('\0')) - {''}
    epic = epic_inventory((root/'docs/handoff/efx-handoff-integral-v1.0.0.md').read_text(encoding='utf-8'),
                          planned, {c['path'] for c in controls})
    policy = master['policies']
    rules = {'naming':('063','path_contract_and_exceptions'),
             'retention':('063','history_metadata_and_legal_hold'),
             'review':('067','dated_review_all_scopes'),
             'normative':('086','applicability_and_license_evidence'),
             'approval':('080','authenticated_owner_decision'),
             'automation':('094','generator_validator_updater_reconciler_by_type'),
             'migration':('092','approved_alias_and_reference_migration'),
             'execution_registration':('076','deduplication_and_registration'),
             'audited_automation':('081','authenticated_pre_and_post_audit'),
             'nonblocking_preparation':('075','technical_preparation_separate_from_acceptance')}
    matrix = {}
    for k in sorted(set(policy)|set(rules)):
        owner, proof = rules.get(k,(None,'unmapped'))
        ref = 'EXEC-000'+owner if owner else None
        matrix[k] = {'candidate_exec':ref,'required_proof':proof,
                     'status':'MISSING_POLICY' if not policy.get(k) else
                              'UNMAPPED' if ref not in planned else 'HOLD_EVIDENCE'}
    pilots = pilot_relationship_diagnostics(work, master)
    ids = [p['pilot_id'] for p in norms]
    ptr = master['active_execution_plan']
    blob = git(root,'rev-parse','HEAD:'+LEDGER)[1].strip()
    return {
        'ledger_version':ledger['version'],'policies':matrix,
        'inventory':dict(Counter(c['kind'] for c in controls)),
        'syntax_errors':[c['path'] for c in controls if c.get('syntax')=='FAIL'],
        'test_files':sum(Path(c['path']).name.startswith('test_') for c in controls),
        'duplicate_workflows':wf['identical_content_groups'],
        'epic_5':epic,
        'aut_without_production_reference':[g['aut'] for g in trace['groups']
            if not any(n.startswith(('tools/','validators/','.github/workflows/')) and
                       not Path(n).name.startswith('test_')
                       for n in g['reference_paths'])],
        'trace_skipped':trace['skipped_paths'],'job_bindings':jobs,
        'open_without_direct_job_label':sorted(set(active)-set(jobs.values())),
        'open_without_executor':sorted(set(active)-set(EXECUTORS)),
        'open':len(active),'declared':plan['remaining'],'delta':counts['remaining_delta'],
        'identifier_errors':links['errors'],'identifier_reconciliation':links,
        'criteria':dict(states),'closure_validation_errors':validate_execution_closure(ledger,root),
        'criterion_schema_gaps':[r['id'] for r in criteria if r['missing'] or r['duplicates'] or r['unsubstantiated']],
        'dependency_cycles':len(deps['cycles']),'unresolved_dependencies':len(deps['unresolved']),
        'pointer':{'version_matches':ptr['version']==ledger['version'],'blob_matches':ptr.get('blob_sha')==blob,
                   'declared_blob':ptr.get('blob_sha'),'current_blob':blob,'id_order_matches':ptr['execution_ids']==list(planned),
                   'counter_matches_active_plan':ptr.get('declared_remaining')==plan['remaining'] and ptr.get('active_plan_selector')=='latest entries[].completion_plan'},
        'register_states':dict(Counter(x['status'] for x in rec['entries'])),
        'history':{'tracked':len(paths),'version_paths':sum('version' in n.split('/') for n in paths),
                   'archive_paths':sum('archive' in n.split('/') for n in paths),
                   'retention':policy.get('retention'),'review':policy.get('review')},
        'requirements':dict(Counter(row['status'] for row in master['activities'])),
        'pilots':{'total':pilots['pilot_count'],'unlinked':len(pilots['unlinked_pilots']),
                  'unknown_links':len(pilots['unknown_pilot_refs']),
                  'missing_refs':{k:sum(not p.get(k) for p in master['pilots'])
                                  for k in ('contract_ref','validator_ref','tests_ref')},
                  'deliverables_unassessed':sum(d.get('applicability')=='NOT_ASSESSED'
                      for p in master['pilots'] for d in p['documentation'])},
        'normative':{'pilot_id_gaps':len({p['id'] for p in master['pilots']}.symmetric_difference(ids)),
                     'duplicate_pilots':len(ids)-len(set(ids)),
                     'unassessed':sum(row.get('applicability')=='NOT_ASSESSED' for row in norms),
                     'empty_requirements':sum(not row.get('requirements') for row in norms)},
        'write_enabled':policy.get('audited_automation',{}).get('write_enabled'),
        'formal_closure':False,'canonical_writeback':False}


def isolation_register_evidence(root, head, ledger, historical, backup, branches, review=None):
    """Bind isolation evidence to existing register snapshots, without authorizing writeback."""
    from validators.dependency_fingerprints import fingerprint_file
    from tools.efx.__main__ import dynamic_main_references, isolation_dependency_paths
    root = Path(root)
    if git(root, 'rev-parse', 'HEAD')[1].strip() != head:
        raise ValueError('ISOLATION_EVIDENCE_SHA_MISMATCH')
    refs = {'refs/heads/' + name: oid for name, oid in branches.items()}
    if 'refs/heads/main' in refs or backup['branches'] != refs:
        raise ValueError('ISOLATION_BACKUP_SCOPE_MISMATCH')
    tracked = git(root, 'ls-files', '-z', '--', '.github/workflows', 'tools')[1].split(chr(0))
    findings = []
    for name in sorted(filter(None, tracked)):
        path = Path(name)
        if (path.suffix in ('.py', '.rb', '.sh', '.js', '.yml', '.yaml')
                and not path.name.startswith('test_') and not path.name.endswith('_test.py')
                and name != 'tools/efx/__main__.py'):
            findings.extend(dynamic_main_references(path, (root / path).read_text(encoding='utf-8')))
    graph = extract(root, head)
    roots = [p for p in tracked if p.startswith('.github/workflows/') and p.endswith(('.yml', '.yaml'))]
    diagnostics = isolation_dependency_paths(graph, roots, findings, review)
    _, planned = rows_by_id(ledger)
    bindings = ['EXEC-000067', 'EXEC-000069', 'EXEC-000082', 'EXEC-000091']
    if not set(bindings).issubset(planned):
        raise ValueError('ISOLATION_EXEC_BINDING_MISSING')
    registers = {p: fingerprint_file(root / p) for p in
                 (LEDGER, WORK, PLAN, 'registers/r.r.register-reconciliation.register.json')}
    return {'source_commit': head, 'ledger_version': ledger['version'],
            'execution_refs': bindings, 'register_sha256': registers,
            'historical_objects': historical, 'backup_sha256': backup['sha256'],
            'explicit_findings': findings, 'dependency_diagnostics': diagnostics,
            'status': 'HOLD' if findings or diagnostics['unresolved'] or diagnostics['skipped'] else 'EVIDENCE_CANDIDATE',
            'canonical_writeback': False, 'formal_closure': False}


def isolation_inputs(evidence, root, m02):
    """Bind only local, allowlisted files. Never persist runner-specific paths."""
    root, m02 = Path(root), Path(m02)
    expected = (LEDGER, WORK, PLAN, 'registers/r.r.register-reconciliation.register.json')
    if set(evidence['register_sha256']) != set(expected):
        raise ValueError('ISOLATION_REGISTER_SCOPE')
    def regular(base, name):
        target = base / name
        if target.resolve() != base.resolve() / name or not target.is_file():
            raise ValueError('ISOLATION_INPUT_MISSING_OR_LINK:' + name)
        return str(target)
    return dict(evidence, backup_path=regular(m02, 'branches.bundle'),
                register_paths={name: regular(root, name) for name in expected})


def isolation_audit(evidence, modules, head):
    """Consolidate existing controls; a 64-hex string is not a verified digest."""
    dependencies = evidence['dependency_diagnostics']

    def verified_digest(digest, path):
        if path is None:
            return None
        if not isinstance(digest, str) or re.fullmatch(r'[0-9a-f]{64}', digest) is None:
            return False
        try:
            from validators.dependency_fingerprints import fingerprint_file
            return fingerprint_file(path) == digest
        except (OSError, ValueError):
            return False

    backup_state = verified_digest(evidence.get('backup_sha256'), evidence.get('backup_path'))
    registers = evidence.get('register_sha256')
    register_paths = evidence.get('register_paths')
    if register_paths is None:
        register_state = None
    elif (not isinstance(registers, dict) or not isinstance(register_paths, dict)
            or len(registers) != 4 or set(registers) != set(register_paths)):
        register_state = False
    else:
        register_state = all(verified_digest(value, register_paths[key]) is True for key, value in registers.items())
    checks = {
        'snapshot': evidence['source_commit'] == head,
        'explicit_references': not evidence['explicit_findings'],
        'reachable_references': not dependencies['paths'],
        'dependency_resolution': not dependencies['unresolved'] and not dependencies['skipped'],
        'transitive_certification': dependencies['transitive_certification'] is True,
        'historical_objects': bool(evidence['historical_objects']),
        'backup_fingerprint': backup_state is True,
        'register_fingerprints': register_state is True,
        'module_reconciliation': modules['M10']['status'] == 'PASS_CANDIDATE',
    }
    hard = ('snapshot', 'explicit_references', 'reachable_references')
    failed = [name for name in hard if not checks[name]]
    if backup_state is False:
        failed.append('backup_fingerprint')
    if register_state is False:
        failed.append('register_fingerprints')
    status = 'FAIL' if failed else 'HOLD' if not all(checks.values()) else 'PASS_CANDIDATE'
    return {'source_commit': head, 'execution_refs': evidence['execution_refs'],
            'checks': checks, 'remaining': sorted(k for k,v in checks.items() if not v),
            'status': status, 'formal_closure': False, 'canonical_writeback': False}


def check_operational_snapshot(branches, env, head):
    """A PR compares against its ChuchuBeleza base, never the temporary merge SHA."""
    expected = operational_pin(env) or head
    observed = branches.get('ChuchuBeleza')
    if 'main' in branches or observed != expected:
        raise ValueError(f'OPERATIONAL_SNAPSHOT_MISMATCH: expected={expected} observed={observed} head={head}')
    return expected


def execute(m02, output):
    m02, output = Path(m02).resolve(), Path(output).resolve()
    report = json.loads((m02 / 'report.json').read_text())
    branches, mirror = report['branches'], m02 / 'mirror.git'
    operational = check_operational_snapshot(branches, os.environ, git(ROOT, 'rev-parse', 'HEAD')[1].strip())
    rows = json.loads((m02 / 'g04-disposition.json').read_text())
    backup = json.loads((m02 / 'g09-backup.json').read_text())
    output.mkdir(parents=True, exist_ok=False)
    head = git(ROOT, 'rev-parse', 'HEAD')[1].strip()
    ledger, plan = load(LEDGER), load(PLAN)
    direct, planned = rows_by_id(ledger)
    fixture_tree = output / 'fixture-tree'
    git(mirror, 'worktree', 'add', '--detach', str(fixture_tree), 'f370583a225b0a305b173b7268484c767cb8e85d')

    def save(name, document):
        (output / name).write_text(json.dumps(document, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')

    controls = automation_inventory(ROOT)
    reconciled = capability_reconciliation(ROOT, controls)
    save('automation-inventory.json', controls)
    save('capability-reconciliation.json', reconciled)
    from remaining_automations import run_remaining
    from integrity_audit import head_inventory_candidate, run_integrity
    save('remaining-automations.json', run_remaining(ROOT, ledger, counts=reconciled['counts'], backup=backup))
    save('integrity-audit.json', run_integrity(ROOT))
    save('integrity-head-candidate.json', head_inventory_candidate(ROOT))
    save('ci-workflow-inventory.json', ci_workflow_inventory(ROOT))
    save('kernel-integration-inventory.json', kernel_integration_inventory(ROOT))
    save('automation-traceability.json', automation_traceability(ROOT, ledger))
    save('evidence-fingerprint-audit.json', evidence_fingerprint_audit(ROOT))
    save('aut03-architecture-inventory.json', aut03_inventory(ROOT, controls))
    save('automatic-reconciliation.json', reconcile_controls(ROOT, ledger))
    # Census is evidence only, available even if a subsequent functional suite fails.
    from pending_inventory import build as build_pending_inventory
    pending_inventory = build_pending_inventory(ROOT, m02, head, direct, planned, controls, ABSORPTION,
                                               operational=operational)
    gap_report = {'source_commit': head, 'ledger_version': ledger['version'],
                  'mode': 'DISCOVERY_ONLY', 'gaps': [], 'program_diagnostics_complete': False,
                  'pending_inventory': pending_inventory, 'formal_closure': False, 'canonical_writeback': False}
    save('automation-gap-report.json', gap_report)
    # Reconcile all supplied candidate ZIP observations without executing archival code.
    from tools.efx.capability_inventory import branch_only_sources, census as capability_census
    save('capability-catalog.json', {'source_commit': head, **capability_census(ROOT),
                                     'branch_only_sources': branch_only_sources(ROOT)})
    from tools.efx.runtime_coverage import measure
    if not os.environ.get('EFX_TRACE_DIR'):  # never measure from inside a measured run
        save('runtime-coverage.json', {'source_commit': head, **measure(ROOT)})
    from zip_candidate_intake import generate as generate_zip_candidates
    zip_summary = generate_zip_candidates(ROOT, head, pending_inventory, save)
    gap_report['zip_candidate_intake'] = zip_summary
    modules = {}
    matrix, modules['M01'] = m01_requirements(ROOT, ledger)
    save('m01-requirements.json', matrix)
    matrix, modules['M03'] = m03_absorption(direct, planned)
    save('m03-absorption.json', matrix)
    modules['M04'] = m04_governance(plan)
    modules['M05'] = m05_identity(plan)
    modules['M06'] = m06_functional(fixture_tree)
    # Execute actual candidate-side functional suites, not synthetic diagnostic
    # probes or tests of main alone. Missing suites remain explicit HOLD.
    functional_runs = []
    for directory, pattern in [('tests','test*.py'),('tools/m02','test*.py'),
                               ('tools/program','test*.py'),('efx/tests','normalizacao_*.py')]:
        folder = ROOT / directory
        if not folder.is_dir() or not any(folder.glob(pattern)):
            functional_runs.append({'directory':directory,'pattern':pattern,'status':'HOLD_NO_SUITE'})
            continue
        cwd = ROOT / 'efx' if directory == 'efx/tests' else ROOT
        start = 'tests' if directory == 'efx/tests' else directory
        run = run_module(['-m','unittest','discover','-s',start,'-p',pattern],cwd)
        functional_runs.append({'directory':directory,'pattern':pattern,**run,
                                'status':'PASS' if run['returncode']==0 and run['tests'] else 'FAIL'})
    functional_failed = any(r['status']=='FAIL' for r in functional_runs)
    save('wave-02-functional-execution.json', {
        'source_commit':head,'ledger_version':ledger['version'],'runs':functional_runs,
        'tests_executed':sum(r.get('tests') or 0 for r in functional_runs),
        'status':'FAIL' if functional_failed else 'HOLD_OFFICIAL_ACCEPTANCE',
        'native_excel_verified':False,'formal_closure':False})
    if functional_failed:
        modules['M06']['status'] = 'FAIL'
    modules['M07'] = m07_integrity()
    modules['M08'] = m08_dossiers(output, direct, planned, ledger['version'], head)
    consolidation, modules['M09'] = m09_consolidation(mirror, branches, rows)
    save('m09-consolidation-plan.json', consolidation)
    from tools.efx.__main__ import reviewed_evidence
    review = reviewed_evidence(head)
    modules['M10'] = m10_bidirectional(mirror, branches, direct, planned, head, review)
    isolation = isolation_register_evidence(ROOT, head, ledger,
         modules['M10']['evidence']['historical_object_evidence'], backup, branches, review)
    save('isolation-register-evidence.json', isolation)
    audit = isolation_audit(isolation_inputs(isolation, ROOT, m02), modules, head)
    deps = isolation['dependency_diagnostics']
    audit['scope_review'] = {
        'dependency_coverage': deps['coverage'],
        'reachable_count': deps['reachable_count'],
        'unresolved': deps['unresolved'], 'skipped': deps['skipped'],
        'module_status': modules['M10']['status'],
        'module_remaining': modules['M10']['remaining'],
        'untested_modules': modules['M10']['evidence']['modules_without_importing_test'],
        'dynamic_dependencies_certified': deps['transitive_certification'],
    }
    print('EXEC-000082 isolation:', json.dumps(audit['checks'], sort_keys=True))
    save('isolation-audit.json', audit)
    from tools.efx.review_conditions import build_conditions
    conditions = build_conditions(ROOT, head)
    save('review-conditions.json', conditions)
    print('EXEC-000082 conditions:', json.dumps(
        {'checks': conditions['checks'], 'blockers': conditions['blockers']}, sort_keys=True))
    from tools.efx.pending_gates import build_pending_gates
    pending = build_pending_gates(ROOT, head)
    save('pending-gates.json', pending)
    print('EXEC-000075 pending gates:', json.dumps({
        'criteria_closable': pending['criterion_closure']['closable_now'],
        'modules_certified': pending['module_certification']['certified_count'],
        'interfaces_verified': pending['operational_integration']['interface_verified'],
    }, sort_keys=True))
    if audit['status'] == 'FAIL':
        modules['M10']['status'] = 'FAIL'
    retirement, modules['M12'] = m12_retirement(mirror, branches, rows, backup)
    blocking = sorted(n for n, m in modules.items() if n != 'M12' and m['status'] != 'PASS_CANDIDATE')
    modules['M11'] = result('HOLD', {'decision': 'NO_GO', 'blocking_modules': blocking},
                            ['homologação e autorização de publicação (pessoa autorizada)'])
    git(mirror, 'worktree', 'remove', '--force', str(fixture_tree))
    final = {'commit': head, 'modules': dict(sorted(modules.items())), 'formal_closure': False,
             'publication_authorized': False, 'deletion_authorized': False}
    # Machine-readable queue: diagnostic results never imply approval.
    queue = []
    for module, item in sorted(modules.items()):
        for index, requirement in enumerate(item['remaining'], 1):
            queue.append({'module': module, 'ordinal': index,
                          'requirement': requirement, 'module_status': item['status'],
                          **bind_pending_control(module, requirement)})
    gap_report['gaps'] = queue
    gap_report['program_diagnostics_complete'] = True
    save('automation-gap-report.json', gap_report)
    save('program-report.json', final)
    lines = ['# EFX program run (M01, M03-M12)', '', '| Module | Status | Remaining |', '|---|---|---|']
    lines += [f"| {n} | {m['status']} | {'; '.join(m['remaining'])[:300]} |" for n, m in final['modules'].items()]
    lines += ['', '## Pending census (non-additive source populations)', '', '| Population | Records |', '|---|---:|']
    lines += [f'| {kind} | {count} |' for kind, count in pending_inventory['counts_by_population'].items()]
    lines += ['', '## ZIP candidate reconciliation', '',
              f"Packages: {zip_summary['packages_read']}; member occurrences: {zip_summary['member_occurrences']}; "
              f"EXEC dossiers: {zip_summary['executions']}; fronts: {zip_summary['fronts']}; "
              f"criteria: {zip_summary['criteria']}; rejected SHA-only checks: {zip_summary['rejected_sha_only_criteria']}.",
              'Missing packages: ' + (', '.join(zip_summary['missing_packages']) or 'none'),
              'Candidate links and byte matches do not prove functional completion.', '',
              'Known source census only; global completeness, approval and writeback remain false.']
    (output / 'summary.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    return final


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('m02_output')
    parser.add_argument('output')
    args = parser.parse_args()
    final = execute(args.m02_output, args.output)
    print((Path(args.output) / 'summary.md').read_text(encoding='utf-8'))
    raise SystemExit(1 if any(m['status'] == 'FAIL' for m in final['modules'].values()) else 0)
