"""Build the unsigned payload M10 and transitive certification already know how to check.

The payload is a condition, not a conclusion. ``module_reconciliation`` and
``transitive_certification`` stay false until an independent reviewer signs it
outside the repository. No criterion is approved and no layer is certified.
"""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

CANDIDATE_COMMIT = 'f370583a225b0a305b173b7268484c767cb8e85d'
ACCEPTED_DRIFT = {
    '00.Template/assets/js/components.min.js': '3017d192bbdcb1709a2805128ed71a80a1a95767',
    '00.Template/assets/js/scripts.min.js': 'd693353e33396b762db330b2a02d886e119c4028',
    'div/assets/js/scripts.js': 'c89b75e778557c53ba77fddb66576c8c712933d6',
    'efx-audit-catalog/SHA256SUMS': 'ee22abf9687d1ec78ca4a7318f17805326a50e95',
    'teste/global-scripts.js': '9122efd5db1c6d6ab2e6b8ff468c3fd2c4e7e724',
}
TEST_BINDING = 'tools/efx/test_review_conditions.py'
REPOSITORY = 'IndiciumFIN/indicium360'


def git(root, *args):
    return subprocess.check_output(['git', '-C', str(root), *args])


def head_files(root):
    files = {}
    for entry in filter(None, git(root, 'ls-tree', '-r', '-z', 'HEAD').split(b'\0')):
        meta, path = entry.split(b'\t', 1)
        mode, kind, oid = meta.decode().split()
        if kind == 'blob' and mode in ('100644', '100755'):
            files[path.decode('utf-8', 'surrogateescape')] = oid
    return files


def implementation_path(row):
    def usable(path):
        name = Path(path).name
        return not name.startswith('test_') and not name.endswith('_test.py')

    code = sorted(path for path in row.get('code') or [] if usable(path))
    if code:
        return code[0]
    owned = sorted(path for path in row.get('owned_artifacts') or [] if usable(path))
    return owned[0] if owned else None


def binding_rows(executions, files, test_path=TEST_BINDING):
    """One structural trace per EXEC. Outcome PASS means the files match, nothing more."""
    rows, missing = [], []
    for execution in executions:
        identifier = execution['id']
        implementation = implementation_path(execution)
        requirement = (execution.get('activity') or '').strip()
        if (not requirement or not implementation or implementation not in files
                or test_path not in files or implementation == test_path):
            missing.append(identifier)
            continue
        payload = {
            'execution': identifier,
            'requirement': requirement,
            'implementation': implementation,
            'implementation_blob': files[implementation],
            'test': test_path,
            'test_blob': files[test_path],
            'binds_criterion': False,
        }
        payload['evidence_sha256'] = hashlib.sha256(
            json.dumps(payload, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
        payload['outcome'] = 'PASS'
        rows.append(payload)
    return rows, missing


def workflow_roots(tracked):
    return sorted(path for path in tracked
                  if path.startswith('.github/workflows/') and path.endswith(('.yml', '.yaml')))


def explicit_main_findings(root, tracked):
    from tools.efx.__main__ import dynamic_main_references
    findings = []
    for name in sorted(tracked):
        path = Path(name)
        if (path.suffix in ('.py', '.rb', '.sh', '.js', '.yml', '.yaml')
                and not path.name.startswith('test_') and not path.name.endswith('_test.py')
                and name != 'tools/efx/__main__.py'):
            findings.extend(dynamic_main_references(path, (Path(root) / path).read_text(encoding='utf-8')))
    return findings


def runtime_section(graph, roots, findings):
    """Shape the runtime proof from the static graph. A signature is still required to apply it."""
    from tools.efx.__main__ import isolation_dependency_paths
    baseline = isolation_dependency_paths(graph, roots, findings, {})
    runtime = {
        'graph_sha256': baseline['graph_sha256'],
        'roots': baseline['roots'],
        'complete': not findings and not baseline['unresolved'] and not baseline['skipped'],
        'edges': [],
        'covered': baseline['reachable'],
        'unresolved': [],
        'violations': [],
    }
    verdict = isolation_dependency_paths(
        graph, roots, findings, {'source_commit': graph.get('commit'), 'runtime': runtime})
    return runtime, verdict['transitive_certification'] is True


def _extract(root, commit):
    m02 = str(Path(root) / 'tools' / 'm02')
    if m02 not in sys.path:
        sys.path.insert(0, m02)
    from dependency_extraction import extract
    return extract(Path(root), commit)


def build_conditions(root, head):
    root = Path(root)
    observed = git(root, 'rev-parse', 'HEAD').decode().strip()
    if observed != head:
        raise ValueError('REVIEW_CONDITIONS_HEAD_MISMATCH')
    from tools.efx.delivery_matrix import build
    matrix = build(root)
    files = head_files(root)
    rows, missing = binding_rows(matrix['executions'], files)
    from tools.program.program_run import module_trace
    population = [row['id'] for row in matrix['executions']]
    trace_ok = module_trace(
        {'source_commit': head, 'm10': {
            'candidate': CANDIDATE_COMMIT, 'accepted_drift': ACCEPTED_DRIFT, 'traces': rows}},
        head, CANDIDATE_COMMIT, ACCEPTED_DRIFT, population, files)
    tracked = [path.decode() for path in filter(
        None, git(root, 'ls-files', '-z', '--', '.github/workflows', 'tools').split(b'\0'))]
    findings = explicit_main_findings(root, tracked)
    graph = _extract(root, head)
    runtime, runtime_ok = runtime_section(graph, workflow_roots(tracked), findings)
    blockers = []
    if missing or not trace_ok:
        blockers.append('INCOMPLETE_EXEC_TRACE')
    if not runtime_ok:
        blockers.append('RUNTIME_GRAPH_NOT_COVERED')
    blockers.append('INDEPENDENT_REVIEW_SIGNATURE')
    return {
        'repository': REPOSITORY,
        'source_commit': head,
        'candidate': CANDIDATE_COMMIT,
        'decision': 'CONDITIONS_READY',
        'author': None,
        'reviewer': None,
        'formal_closure': False,
        'certified': False,
        'canonical_writeback': False,
        'trace_outcome_scope': 'FILE_BINDING_ONLY',
        'signature': {
            'namespace': 'efx-review-v1',
            'files': ['review.json', 'review.sig', 'allowed_signers'],
            'reviewer_must_differ_from_author_and_actor': True,
            'directory_must_be_outside_repository': True,
            'decision_required_to_apply': 'PASS',
        },
        'm10': {
            'candidate': CANDIDATE_COMMIT,
            'accepted_drift': ACCEPTED_DRIFT,
            'traces': rows,
            'missing_executions': missing,
        },
        'runtime': runtime,
        'checks': {
            'trace_accepted_by_module_trace': trace_ok is True,
            'transitive_payload_accepted': runtime_ok is True,
            'independent_review_present': False,
        },
        'module_reconciliation': False,
        'transitive_certification': False,
        'blockers': blockers,
    }
