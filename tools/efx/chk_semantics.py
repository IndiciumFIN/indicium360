"""Semantic verdict for one CHK. A matching meaning is still not a closed gate."""
import json
import subprocess
from pathlib import Path

from tools.efx.delivery_matrix import CRITERIA, build
from validators.validate_registers import validate_evidence_reference

HUMAN = ('CHK-01', 'CHK-10', 'CHK-12', 'CHK-13')
CONTENT = ('CHK-02', 'CHK-03', 'CHK-04', 'CHK-05')
RECORDED = ('CHK-06', 'CHK-07', 'CHK-08', 'CHK-09', 'CHK-11')
# These files are rewritten by inventory, matrix or linkage commits. A hash of
# them inside the ledger is stale as soon as the next snapshot is written.
VOLATILE = {
    'MAIN-INVENTORY.json',
    'registers/pilot-registry.v0.2.0.json',
    'registers/work-status/r.w.artifact-work-status.register.json',
    'registers/execution/r.e.execution-ledger.register.json',
    'registers/execution/r.e.activity-linkage.register.json',
    'registers/execution/r.e.delivery-matrix.register.json',
    'registers/execution/r.e.file-ownership.register.json',
    'audit/au.lote-02-vinculos-propostos.report.csv',
    'audit/chk-evidence/gaps.json',
    'planning/p.m.master-plan.plan.json',
}


def evidence_kind(items, root):
    if not items:
        return 'EMPTY'
    if all(isinstance(item, str) and validate_evidence_reference(item, root) for item in items):
        return 'INTEGRITY'
    return 'PROSE'


def _artifacts(root, paths):
    mismatches = []
    for path in paths:
        file = Path(root) / path
        if file.is_symlink() or not file.is_file():
            mismatches.append(path)
            continue
        try:
            head = subprocess.check_output(
                ['git', '-C', str(root), 'rev-parse', 'HEAD:' + path],
                text=True, stderr=subprocess.DEVNULL).strip()
            blob = subprocess.check_output(
                ['git', '-C', str(root), 'hash-object', '--', path],
                text=True, stderr=subprocess.DEVNULL).strip()
        except subprocess.CalledProcessError:
            mismatches.append(path)
            continue
        if head != blob:
            mismatches.append(path)
    return mismatches


def _boundary(execution):
    scope = str(execution.get('scope') or '').strip()
    activity = str(execution.get('activity') or execution.get('title') or '').strip()
    return execution.get('scope_boundary') or scope or activity


def _confirmation(execution, root):
    """CHK-01 is confirmed only when the cited file repeats the recorded boundary."""
    recorded = {row['id']: row for row in execution.get('criteria') or []}
    evidence = (recorded.get('CHK-01') or {}).get('evidence') or []
    if evidence_kind(evidence, root) != 'INTEGRITY':
        return False, ['HUMAN_DECISION_ABSENT']
    expected = _boundary(execution)
    for ref in evidence:
        relative = ref.split('#', 1)[0][5:]
        try:
            document = json.loads((Path(root) / relative).read_text(encoding='utf-8'))
        except (OSError, UnicodeError, json.JSONDecodeError):
            continue
        rows = document.get('rows') if isinstance(document, dict) else None
        matched = next((row for row in rows or [] if row.get('execution') == execution.get('id')), None)
        if matched is None:
            continue
        if (document.get('result') == 'CONFIRMED' and matched.get('decision') == 'CONFIRMADO'
                and str(matched.get('responsible') or '').strip() and matched.get('included') == expected):
            return True, []
    return False, ['HUMAN_DECISION_ABSENT']


def _content(criterion, execution, certificates, root):
    if criterion == 'CHK-02':
        rows = execution.get('subactivities') or []
        malformed = [row.get('id') for row in rows
                     if not row.get('id') or not str(row.get('activity') or '').strip() or not row.get('status')]
        gaps = (['NO_ACTIVITY'] if not rows else []) + (['MALFORMED_ACTIVITY'] if malformed else [])
        return not gaps, gaps
    if criterion == 'CHK-03':
        paths = [path for path in (execution.get('owned_artifacts') or []) if path not in VOLATILE]
        mismatches = _artifacts(root, paths)
        gaps = (['NO_ARTIFACT'] if not paths else []) + (['ARTIFACT_MISMATCH'] if mismatches else [])
        return not gaps, gaps
    if criterion == 'CHK-04':
        dependencies = execution.get('dependencies') or []
        unknown = [item for item in dependencies if item not in certificates]
        open_dependencies = [item for item in dependencies
                             if item not in unknown and certificates[item] != 'ELIGIBLE_FOR_REVIEW']
        gaps = ((['NO_DEPENDENCY'] if not dependencies else [])
                + (['UNKNOWN_DEPENDENCY'] if unknown else [])
                + (['OPEN_DEPENDENCY'] if open_dependencies else []))
        return not gaps, gaps
    if criterion == 'CHK-05':
        return False, ['DECISION_PER_ARTIFACT_ABSENT']
    return False, ['NOT_CONTENT']


def _recorded(criterion, kind):
    if kind == 'PROSE':
        return False, ['PROSE_NOT_EVIDENCE']
    if kind != 'INTEGRITY':
        return False, ['EVIDENCE_ABSENT']
    if criterion == 'CHK-09':
        return False, ['CI_RUN_NOT_AUTHENTICATED']
    if criterion == 'CHK-08':
        return False, ['RESULT_ABSENT']
    if criterion == 'CHK-11':
        return False, ['RECONCILIATION_RECORD_ABSENT']
    return False, ['SCOPE_RESULT_ABSENT']


def _authenticated_ci(execution, root):
    """CHK-09 matches only a completed successful run that covered every declared step."""
    evidence = next((row.get('evidence') or [] for row in execution.get('criteria') or [] if row.get('id') == 'CHK-09'), [])
    if evidence_kind(evidence, root) != 'INTEGRITY':
        return False, ['CI_RUN_NOT_AUTHENTICATED']
    for ref in evidence:
        try:
            document = json.loads((Path(root) / ref.split('#', 1)[0][5:]).read_text(encoding='utf-8'))
        except (OSError, UnicodeError, json.JSONDecodeError, IndexError):
            continue
        if not isinstance(document, dict) or document.get('conclusion') != 'success':
            continue
        jobs = {job.get('name'): job.get('conclusion') for job in document.get('jobs') or []}
        matched = next((row for row in document.get('rows') or [] if row.get('execution') == execution.get('id')), None)
        if (matched and matched.get('result') == 'QUALIFIED' and matched.get('sha') == document.get('head_sha')
                and matched.get('jobs') and all(jobs.get(name) == 'success' for name in matched['jobs'])):
            return True, []
    return False, ['CI_RUN_NOT_AUTHENTICATED']


def evaluate(execution, certificates, root):
    """One verdict per CHK. semantic_ok does not accept, certify, or write."""
    root = Path(root)
    recorded = {row['id']: row for row in execution.get('criteria') or []}
    rows = []
    for criterion in CRITERIA:
        kind = evidence_kind((recorded.get(criterion) or {}).get('evidence') or [], root)
        if criterion == 'CHK-01':
            ok, gaps = _confirmation(execution, root)
            verdict = 'SEMANTIC_OK' if ok else 'AWAITING_PERSON'
        elif criterion == 'CHK-09':
            ok, gaps = _authenticated_ci(execution, root)
            verdict = 'SEMANTIC_OK' if ok else 'SEMANTIC_GAP'
        elif criterion in HUMAN:
            gaps = ['AUTHENTICATION_ABSENT'] if kind == 'INTEGRITY' else ['HUMAN_DECISION_ABSENT']
            ok = False
            verdict = 'AWAITING_PERSON'
        elif criterion in CONTENT:
            ok, gaps = _content(criterion, execution, certificates, root)
            if kind == 'PROSE':
                gaps = gaps + ['PROSE_NOT_EVIDENCE']
            verdict = 'SEMANTIC_OK' if ok else 'SEMANTIC_GAP'
        else:
            ok, gaps = _recorded(criterion, kind)
            verdict = 'SEMANTIC_OK' if ok else 'SEMANTIC_GAP'
        rows.append({'execution_id': execution['id'], 'criterion': criterion, 'verdict': verdict,
                     'semantic_ok': ok, 'evidence_kind': kind, 'gaps': gaps,
                     'accepted': False, 'formal_closure': False, 'writes_ledger': False})
    return rows


def evaluate_all(root):
    root = Path(root)
    executions = build(root)['executions']
    certificates = {row['id']: row['certificate'] for row in executions}
    from tools.efx.chk_evidence import scope_boundaries
    boundaries = scope_boundaries(root)
    for execution in executions:
        execution['scope_boundary'] = (boundaries.get(execution['id']) or {}).get('included', '')
    rows = [item for execution in executions for item in evaluate(execution, certificates, root)]
    if any(row['accepted'] or row['formal_closure'] or row['writes_ledger'] for row in rows):
        raise ValueError('SEMANTIC_OVERREACH')
    return {'executions': len(executions), 'instances': len(rows),
            'semantic_ok': sum(row['semantic_ok'] for row in rows),
            'awaiting_person': sum(row['verdict'] == 'AWAITING_PERSON' for row in rows),
            'prose_refused': sum(row['evidence_kind'] == 'PROSE' and not row['semantic_ok'] for row in rows),
            'rows': rows, 'accepted': 0, 'formal_closure': False, 'writes_ledger': False}
