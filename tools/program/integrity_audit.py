"""Compare the artifact register to the commit it names, and that commit to HEAD.

A Git blob id is not a content SHA-256. A matching historical snapshot is not
certification of the current tree, and a matching version string is not a
matching ledger blob.
"""
import hashlib
import json
import re
import subprocess
from collections import Counter
from pathlib import Path

LEDGER = 'registers/execution/r.e.execution-ledger.register.json'
WORK = 'registers/work-status/r.w.artifact-work-status.register.json'
PLAN = 'planning/p.m.master-plan.plan.json'


def _git(root, *args):
    return subprocess.check_output(['git', '-C', str(root), *args], text=True, timeout=60)


def git_blobs(root, rev):
    raw = subprocess.check_output(['git', '-C', str(root), 'ls-tree', '-r', '-z', rev], timeout=60)
    tree = {}
    for record in raw.split(b'\0'):
        if not record:
            continue
        meta, path = record.split(b'\t', 1)
        mode, kind, oid = meta.decode('ascii').split()
        if kind == 'blob':
            tree[path.decode('utf-8', 'surrogateescape')] = oid
    return tree


def ledger_identity(root, ledger, plan):
    head_blob = _git(root, 'rev-parse', 'HEAD:' + LEDGER).strip()
    worktree_blob = _git(root, 'hash-object', '--', LEDGER).strip()
    pointer = plan.get('active_execution_plan') or {}
    declared = pointer.get('blob_sha')
    return {'version': ledger.get('version'), 'declared_version': pointer.get('version'),
            'version_matches': ledger.get('version') == pointer.get('version'),
            'declared_blob': declared, 'head_blob': head_blob, 'worktree_blob': worktree_blob,
            'consistent': declared == head_blob == worktree_blob and ledger.get('version') == pointer.get('version')}


def integrity_audit(register, source_tree, head_tree, pointer, head):
    artifacts = register.get('artifacts') or []
    paths = [row.get('path') for row in artifacts]
    duplicate = sorted(path for path, count in Counter(paths).items() if count > 1)
    source_mismatch, head_mismatch = [], []
    source_match = head_match = 0
    for row in artifacts:
        path, oid = row.get('path'), row.get('blob_sha')
        source_oid = source_tree.get(path)
        head_oid = head_tree.get(path)
        if source_oid == oid:
            source_match += 1
        else:
            source_mismatch.append({'path': path, 'registered': oid, 'source': source_oid})
        if head_oid == oid:
            head_match += 1
        else:
            head_mismatch.append({'path': path, 'registered': oid, 'head': head_oid})
    registered = set(paths)
    source_only = sorted(set(source_tree) - registered)
    head_only = sorted(set(head_tree) - registered)
    source_exact = (not duplicate and not source_mismatch and not source_only
                    and len(artifacts) == len(source_tree))
    dependencies = sum(1 for row in artifacts if row.get('stage_dependencies'))
    pointer_ok = bool(pointer.get('consistent'))
    if not source_exact or duplicate:
        status = 'FAIL'
        describes = 'NOT_EXACT'
    elif register.get('source_commit') == head:
        status = 'HOLD'
        describes = 'HEAD'
    else:
        status = 'HOLD'
        describes = 'DECLARED_SOURCE_COMMIT_NOT_HEAD'
    holds = []
    if status == 'FAIL':
        holds.append('SOURCE_TREE_MISMATCH')
    if register.get('source_commit') != head:
        holds.append('REGISTER_NOT_HEAD')
    if head_match != len(artifacts) or head_only:
        holds.append('HEAD_DIVERGENCE')
    if not pointer_ok:
        holds.append('LEDGER_POINTER_INCONSISTENT')
    if dependencies != len(artifacts):
        holds.append('FINGERPRINT_DEPENDENCIES_ABSENT')
    holds.append('CONTENT_SHA256_NOT_THE_REGISTER_IDENTITY')
    return {'status': status, 'holds': holds, 'source_commit': register.get('source_commit'), 'head': head,
            'source_exact': source_exact, 'registered': len(artifacts),
            'source_blob_matches': source_match, 'source_mismatches': source_mismatch[:20],
            'source_unregistered': source_only[:20], 'duplicate_paths': duplicate,
            'head_blob_matches': head_match, 'head_overlap': head_match + sum(1 for row in head_mismatch if row['head']),
            'head_absent': sum(1 for row in head_mismatch if row['head'] is None),
            'head_mismatches': [row for row in head_mismatch if row['head']][:20],
            'head_unregistered': len(head_only),
            'register_describes': describes,
            'pointer': pointer, 'stage_dependency_manifests': dependencies,
            'stage_fingerprints_recomputable': dependencies == len(artifacts) and dependencies > 0,
            'identity': 'GIT_BLOB_OID', 'content_sha256_verified': False,
            'certified': False, 'formal_closure': False, 'canonical_writeback': False,
            'publication_authorized': False}


PILOT_BY_SUFFIX = {
    '.py': 'PIL-PYTHON', '.md': 'PIL-MARKDOWN', '.html': 'PIL-HTML', '.htm': 'PIL-HTML',
    '.js': 'PIL-JAVASCRIPT', '.cjs': 'PIL-JAVASCRIPT_COMMONJS', '.mjs': 'PIL-JAVASCRIPT',
    '.css': 'PIL-CSS', '.png': 'PIL-IMAGE_PNG', '.jpg': 'PIL-IMAGE_JPEG', '.jpeg': 'PIL-IMAGE_JPEG',
    '.webp': 'PIL-IMAGE_WEBP', '.ttf': 'PIL-FONT_TTF', '.woff2': 'PIL-FONT_WOFF2',
    '.xml': 'PIL-XML', '.zip': 'PIL-ZIP', '.sh': 'PIL-SHELL', '.ps1': 'PIL-POWERSHELL',
    '.sql': 'PIL-SQL_MIGRATION', '.ts': 'PIL-TYPESCRIPT', '.tsx': 'PIL-TYPESCRIPT',
    '.jsx': 'PIL-JSX', '.yml': 'PIL-GITHUB_WORKFLOW', '.yaml': 'PIL-GITHUB_WORKFLOW',
}


def pilot_for_path(path):
    name = path.rsplit('/', 1)[-1]
    if name == 'CODEOWNERS':
        return 'PIL-CODEOWNERS'
    if name == '.gitignore':
        return 'PIL-GIT_IGNORE'
    if name == '.gitattributes':
        return 'PIL-GIT_ATTRIBUTES'
    suffix = Path(name).suffix.lower()
    if suffix == '.py' and (name.startswith('test_') or name.endswith('_test.py')):
        return 'PIL-PYTHON_TEST'
    if suffix == '.py' and path.startswith('tools/'):
        return 'PIL-PYTHON_TOOL'
    if suffix == '.json' and 'schema' in name.lower():
        return 'PIL-JSON_SCHEMA'
    if suffix == '.json':
        return 'PIL-JSON_OTHER'
    return PILOT_BY_SUFFIX.get(suffix)


def candidate_rows(entries):
    """entries are (path, git blob oid, blob bytes). SHA-256 is of those bytes, not of the Git object."""
    rows = []
    for path, oid, raw in entries:
        if not isinstance(oid, str) or re.fullmatch(r'[0-9a-f]{40}', oid) is None:
            raise ValueError('INVALID_BLOB')
        if not isinstance(raw, (bytes, bytearray)):
            raise ValueError('INVALID_BLOB_BYTES')
        pilot = pilot_for_path(path)
        rows.append({'path': path, 'blob_sha': oid,
                     'content_sha256': hashlib.sha256(raw).hexdigest(),
                     'pilot_ref': pilot,
                     'status': 'CANDIDATE_PILOT' if pilot else 'HOLD_PILOT_UNMAPPED'})
    return rows


def candidate_document(head, rows):
    mapped = sum(row.get('pilot_ref') is not None for row in rows)
    return {'source_commit': head, 'count': len(rows), 'pilot_mapped': mapped,
            'passes_register_validator': False,
            'blocker': 'PILOT_REF_ABSENT' if mapped != len(rows) else 'VALIDATOR_NOT_RUN',
            'pointer_blob_repair_authorized': False, 'applied': False, 'rows': rows,
            'formal_closure': False, 'canonical_writeback': False, 'publication_authorized': False}


def blob_bytes_batch(root, oids):
    wanted = list(dict.fromkeys(oids))
    if not wanted:
        return {}
    raw = subprocess.check_output(['git', '-C', str(root), 'cat-file', '--batch'],
                                  input=('\n'.join(wanted) + '\n').encode(), timeout=60)
    found, offset = {}, 0
    for oid in wanted:
        header_end = raw.index(b'\n', offset)
        name, kind, size = raw[offset:header_end].decode('ascii').split()
        size = int(size)
        start = header_end + 1
        if name != oid or kind != 'blob' or start + size > len(raw):
            raise ValueError('BLOB_BATCH_MISMATCH')
        found[oid] = raw[start:start + size]
        offset = start + size + 1
    return found


def head_inventory_candidate(root):
    root = Path(root)
    head = _git(root, 'rev-parse', 'HEAD').strip()
    tree = sorted(git_blobs(root, 'HEAD').items())
    blobs = blob_bytes_batch(root, [oid for _, oid in tree])
    document = candidate_document(head, candidate_rows([(path, oid, blobs[oid]) for path, oid in tree]))
    if document['applied'] or document['canonical_writeback'] or document['passes_register_validator']:
        raise ValueError('HEAD_CANDIDATE_OVERREACH')
    return document


def run_integrity(root):
    root = Path(root)
    register = json.loads((root / WORK).read_text(encoding='utf-8'))
    ledger = json.loads((root / LEDGER).read_text(encoding='utf-8'))
    plan = json.loads((root / PLAN).read_text(encoding='utf-8'))
    head = _git(root, 'rev-parse', 'HEAD').strip()
    report = integrity_audit(register, git_blobs(root, register['source_commit']), git_blobs(root, 'HEAD'),
                             ledger_identity(root, ledger, plan), head)
    if report['certified'] or report['formal_closure'] or report['canonical_writeback']:
        raise ValueError('INTEGRITY_AUDIT_OVERREACH')
    return report
