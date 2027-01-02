"""Build CHK evidence from the tree. A gap is recorded. It is not an approval.

CHK-03 evidence is the blob list of the execution's stable owned files. The
ledger receives that evidence only when every blob matches HEAD. Human checks
and failed checks stay open. Volatile registers are never cited.
"""
import hashlib
import json
import subprocess
from pathlib import Path

from tools.efx.chk_gates import LEDGER, _targets, close_gate
from tools.efx.chk_semantics import VOLATILE, evaluate_all
from tools.efx.delivery_matrix import build

ROOT_EVIDENCE = Path('audit/chk-evidence')


def _blob(root, path):
    return subprocess.check_output(
        ['git', '-C', str(root), 'hash-object', '--', path], text=True).strip()


def chk03_document(execution, root):
    root = Path(root)
    paths = [path for path in execution.get('owned_artifacts') or [] if path not in VOLATILE]
    artifacts = []
    for path in paths:
        file = root / path
        if file.is_symlink() or not file.is_file():
            return None
        try:
            blob = _blob(root, path)
            head = subprocess.check_output(
                ['git', '-C', str(root), 'rev-parse', 'HEAD:' + path],
                text=True, stderr=subprocess.DEVNULL).strip()
        except subprocess.CalledProcessError:
            return None
        if blob != head:
            return None
        artifacts.append({'path': path, 'blob': blob})
    if not artifacts:
        return None
    return {'version': '1.0.0', 'execution': execution['id'], 'criterion': 'CHK-03',
            'result': 'PASS', 'rule': 'STABLE_ARTIFACT_BLOBS', 'artifacts': artifacts,
            'formal_closure': False, 'reviewer_authenticated': False, 'writes_ledger': False}


def _write(root, relative, document):
    target = Path(root) / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(document, ensure_ascii=False, indent=2) + '\n'
    target.write_text(payload, encoding='utf-8')
    digest = hashlib.sha256(payload.encode()).hexdigest()
    return f'file:{relative}#sha256:{digest}'


def write_gaps(root):
    """One catalogue of the checks that do not pass. It cannot close a gate."""
    rows = [{'execution': row['execution_id'], 'criterion': row['criterion'],
             'verdict': row['verdict'], 'gaps': row['gaps']}
            for row in evaluate_all(root)['rows'] if not row['semantic_ok']]
    document = {'version': '1.0.0', 'result': 'GAP', 'rows': rows,
                'formal_closure': False, 'writes_ledger': False}
    return _write(root, 'audit/chk-evidence/gaps.json', document)


def write_chk01(root):
    """Record the scope already written on each execution. A person still confirms it."""
    root = Path(root)
    ledger = json.loads((root / LEDGER).read_text(encoding='utf-8'))
    rows = []
    for entry in _targets(ledger):
        activity = str(entry.get('activity') or entry.get('title') or '').strip()
        scope = str(entry.get('scope') or '').strip()
        included = scope or activity
        if not included:
            continue
        rows.append({'execution': entry['id'], 'included': included, 'activity': activity,
                     'excluded': None, 'delimitation': 'SCOPE_RECORDED' if scope else 'ACTIVITY_ONLY',
                     'responsible': None, 'decision': None})
    document = {'version': '1.0.0', 'criterion': 'CHK-01', 'result': 'RECORDED_NOT_CONFIRMED',
                'rows': rows, 'formal_closure': False, 'reviewer_authenticated': False,
                'writes_ledger': False}
    return _write(root, 'audit/chk-evidence/CHK-01.json', document)


def apply_missing_chk03(root):
    """Create CHK-03 evidence and close that gate only where the blobs match."""
    root = Path(root)
    ledger = json.loads((root / LEDGER).read_text(encoding='utf-8'))
    executions = {row['id']: row for row in build(root)['executions']}
    closed = []
    for entry in _targets(ledger):
        criteria = (entry.get('formal_closure_check') or {}).get('criteria') or []
        row = next((item for item in criteria if item.get('id') == 'CHK-03'), None)
        if row is None or row.get('status') == 'APROVADO':
            continue
        document = chk03_document(executions[entry['id']], root)
        if document is None:
            continue
        relative = f'audit/chk-evidence/{entry["id"]}-CHK-03.json'
        row['status'] = 'APROVADO'
        row['evidence'] = [_write(root, relative, document)]
        close_gate(entry, 'CHK-03', root)
        closed.append(entry['id'])
    if closed:
        (root / LEDGER).write_text(json.dumps(ledger, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return closed
