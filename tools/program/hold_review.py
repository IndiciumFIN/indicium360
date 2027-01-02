"""Generate every missing artefact as a HOLD_REVIEW draft. Invents no norm, approval, licence or official result."""
import argparse, hashlib, json, sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT / 'tools' / 'm02')]
from dependency_extraction import extract
from disposition import files
from program_run import ABSORPTION, LEDGER, exec_id, git, load, m08_dossiers, rows_by_id
from validators.register_versions import latest

TODO = 'TO_DEFINE'
LAYERS = {'.github': 'ci', 'tests': 'test', 'validators': 'validation', 'tools': 'tooling', 'registers': 'registers',
          'governance': 'governance', 'planning': 'planning', 'audit': 'audit', 'efx': 'product',
          'efx-audit-catalog': 'audit-snapshot'}


def document(kind, source, rows, **extra):
    return {'register': kind, 'status': 'HOLD_REVIEW', 'approval': 'PENDING', 'source_commit': source,
            'count': len(rows), 'rows': rows, **extra}


def pilot_contracts(plan, matrix):
    refs = {p['pilot_id']: p['candidate_source_refs'] for p in matrix['pilots']}
    return [{'pilot_id': p['id'], 'type': p['type'], 'inputs': TODO, 'outputs': TODO, 'acceptance': TODO,
             'candidate_source_refs': refs.get(p['id'], []), 'applicability': 'NOT_ASSESSED',
             'validator_ref': p.get('validator_ref') or TODO, 'tests_ref': p.get('tests_ref') or TODO,
             'status': 'HOLD_REVIEW'} for p in plan['pilots']]


def requirement_comparison(planned):
    rows = []
    for successor, originals in ABSORPTION.items():
        target = planned.get(exec_id(successor), {})
        for number in originals:
            item = planned.get(exec_id(number), {})
            rows.append({'original': exec_id(number), 'original_activity': item.get('activity'),
                         'original_subactivities': [s.get('activity') for s in item.get('subactivities', [])],
                         'successor': exec_id(successor), 'successor_activity': target.get('activity'),
                         'successor_subactivities': [s.get('activity') for s in target.get('subactivities', [])],
                         'absorbed': TODO, 'reviewer': TODO})
    return rows


def suggestion(row):
    if row['classification'] == 'HOLD':
        return 'COMPARE_BOTH_VERSIONS'
    if row['path'].startswith(('registers/', 'audit/', 'planning/', 'governance/', 'validators/', 'tests/', 'tools/')):
        return 'INCORPORATE'
    return 'ARCHIVE'


def findings():
    text = [
        ('R01', 'HIGH', 'main sem proteção de branch', 'configurar no GitHub'),
        ('R02', 'HIGH', 'revisão de conteúdo dos artefatos pendente', 'revisão humana'),
        ('R03', 'HIGH', 'pilotos sem contrato homologado', 'revisar pilot-contracts'),
        ('R04', 'MEDIUM', 'reconciliação dos registros cita versão anterior do Ledger', 'atualizar o registro canônico'),
        ('R05', 'MEDIUM', 'contador de EXECs: 42 declaradas e 38 abertas', 'EXEC-000073'),
        ('R06', 'MEDIUM', 'SHA256SUMS de efx/ cobre parte dos arquivos', 'revisar efx.SHA256SUMS.candidate'),
        ('R07', 'MEDIUM', 'repositório sem licença', 'decisão do titular'),
        ('R08', 'MEDIUM', 'auditor independente não implantado', 'decisão do titular'),
    ]
    return [{'id': i, 'severity': s, 'finding': f, 'next_action': a, 'status': 'OPEN'} for i, s, f, a in text]


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False, indent=1) + '\n'
    path.write_text(text, encoding='utf-8')


def execute(m02, output):
    m02, output = Path(m02).resolve(), Path(output).resolve()
    output.mkdir(parents=True, exist_ok=False)
    report = json.loads((m02 / 'report.json').read_text())
    mirror, branches = m02 / 'mirror.git', report['branches']
    head = git(ROOT, 'rev-parse', 'HEAD')[1].strip()
    ledger, plan = load(LEDGER), load('planning/p.m.master-plan.plan.json')
    matrix_path = latest(ROOT, 'normative-matrix').relative_to(ROOT).as_posix()
    matrix = load(matrix_path)
    direct, planned = rows_by_id(ledger)
    tree = files(ROOT, head)
    tree = {p: r for p, r in tree.items() if not p.startswith('review/')}
    edges = [e for e in extract(ROOT, head)['edges'] if not e[0].startswith('review/')]

    directories = Counter(str(Path(p).parent) for p in tree)
    save(output / 'registers/directory.register.json', document(
        'directory', head, [{'directory': d, 'files': n} for d, n in sorted(directories.items())]))
    save(output / 'registers/architecture-layer.register.json', document('architecture-layer', head, [
        {'path': p, 'layer': LAYERS.get(p.split('/')[0], TODO)} for p in sorted(tree)]))
    scripts = sorted(p for p in tree if p.endswith(('.py', '.sh', '.cjs')))
    save(output / 'registers/script-test.register.json', document('script-test', head, [
        {'script': p, 'tested_by': sorted(a for a, b in edges if b == p and 'test' in a)} for p in scripts]))
    save(output / 'registers/dependency.register.json', document(
        'dependency', head, [{'source': a, 'target': b, 'fingerprint': tree[b]['sha']} for a, b in edges if b in tree]))
    save(output / 'registers/evidence.register.json', document('evidence', head, [
        {'execution_id': k, 'commit': v.get('commit'), 'checkpoint_ref': v.get('checkpoint_ref'),
         'historical': v.get('historical_reconciliation'), 'authenticated': False} for k, v in sorted(direct.items())]))
    save(output / 'registers/normative.register.json', document(
        'normative', head, matrix['pilots'], catalog=matrix['source_catalog']))
    save(output / 'registers/risk-issue.register.json', document('risk-issue', head, findings()))
    save(output / 'contracts/pilot-contracts.candidate.json', document(
        'pilot-contracts', head, pilot_contracts(plan, matrix)))
    save(output / 'm03/requirement-comparison.json', document(
        'requirement-comparison', head, requirement_comparison(planned)))
    rows = json.loads((m02 / 'g04-disposition.json').read_text())
    pending = [dict(branch=r['branch'], path=r['path'], blob_sha=r['blob_sha'], classification=r['classification'],
                    suggested=suggestion(r), decision=TODO)
               for r in rows if r['classification'] in ('HOLD', 'INCORPORATE') and r['branch'] != 'ChuchuBeleza']
    save(output / 'm02/disposition-decisions.json', document('disposition-decisions', head, pending))

    # Characterisation of current behaviour, so changes are detected. Not an official expected result.
    main = files(mirror, 'f370583a225b0a305b173b7268484c767cb8e85d')
    lines = [f"{hashlib.sha256(git_bytes(mirror, main[p]['sha'])).hexdigest()}  ./{p[4:]}"
             for p in sorted(main) if p.startswith('efx/') and p != 'efx/SHA256SUMS']
    save(output / 'integrity/efx.SHA256SUMS.candidate', '\n'.join(lines) + '\n')
    save(output / 'm06/expected-results.candidate.json', document(
        'expected-results', 'f370583a225b0a305b173b7268484c767cb8e85d', projection_snapshot(mirror, main),
        nature='CHARACTERIZATION_OF_CURRENT_OUTPUT_NOT_OFFICIAL'))
    m08_dossiers(output, direct, planned, ledger['version'], head)
    save(output / 'proposals/CODEOWNERS.proposal', '# HOLD_REVIEW: preencher o responsável e mover para .github/CODEOWNERS\n'
         '# /efx/  RESPONSAVEL\n# /registers/  RESPONSAVEL\n# /.github/  RESPONSAVEL\n')
    save(output / 'proposals/branch-protection.proposal.json', {
        'status': 'HOLD_REVIEW', 'applied': False, 'branch': 'ChuchuBeleza',
        'require_pull_request': True, 'required_checks': ['integrity', 'functional', 'python-windows'],
        'allow_force_pushes': False, 'allow_deletions': False})
    save(output / 'proposals/licence.md', '# Licença (HOLD_REVIEW)\n\nNenhum arquivo LICENSE foi criado. '
         'A escolha (proprietária ou aberta, e qual) é do titular do repositório.\n')
    save(output / 'README.md', '# Artefatos em HOLD_REVIEW\n\nGerados por `tools/program/hold_review.py`. '
         'Nada aqui está aprovado. `TO_DEFINE` marca o que precisa de decisão. Não substituem registros canônicos.\n')
    return {'files': sum(p.is_file() for p in output.rglob('*')), 'pending_dispositions': len(pending)}


def git_bytes(repo, oid):
    from commit_divergence import git as raw
    return raw(repo, 'cat-file', 'blob', oid)[1]


def projection_snapshot(mirror, main):
    """Run the pinned projections module over its pinned catalog and hash each mode."""
    import subprocess, tempfile
    names = ('projections.py', 'finance_python_core_catalog.v1.0.0.json')
    with tempfile.TemporaryDirectory() as tmp:
        for name in names:
            (Path(tmp) / name).write_bytes(git_bytes(mirror, main['efx/products/python/' + name]['sha']))
        rows = []
        for mode in ('SMART', 'EFX', 'FAMILIAR'):
            out = subprocess.run([sys.executable, '-I', '-B', str(Path(tmp) / names[0]), mode],
                                 capture_output=True, check=True, timeout=60).stdout
            rows.append({'case': f'projections {mode}', 'items': len(json.loads(out)['items']),
                         'sha256': hashlib.sha256(out).hexdigest()})
    return rows


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('m02_output')
    parser.add_argument('output')
    args = parser.parse_args()
    print(json.dumps(execute(args.m02_output, args.output)))
