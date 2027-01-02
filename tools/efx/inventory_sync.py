"""Align the operational inventory with the git tree without erasing history.

Files without a historical identity stay explicitly unassigned. Suffix votes
are not pilot evidence. Human approval stays pending.
"""
import json
import subprocess
from collections import Counter
from pathlib import Path

from tools.efx.historical_scope import UNASSIGNED, census

INVENTORY = 'MAIN-INVENTORY.json'
STATUS = 'registers/work-status/r.w.artifact-work-status.register.json'
PILOTS = 'registers/pilot-registry.v0.2.0.json'


def reset_changed_evidence(previous, stages, *, changed_blob=False, changed_identity=False):
    """Reset candidate stage evidence after an artifact or identity changes."""
    if changed_blob or changed_identity or not (previous or {}).get('stages'):
        return (
            {stage: 'DONE' if stage == 'inventory' else 'PENDING' for stage in stages},
            {},
        )
    return previous['stages'], previous.get('stage_fingerprints') or {}


def carried_evidence(previous, *, changed):
    """Evidence records follow an artifact only while blob and identity are unchanged."""
    return [] if changed or not previous else list(previous.get('evidence') or [])


def git_rows(root, ref='HEAD'):
    raw = subprocess.check_output(['git', 'ls-tree', '-r', '-t', '-l', '-z', ref], cwd=root)
    rows = []
    for entry in filter(None, raw.split(b'\0')):
        meta, path = entry.split(b'\t', 1)
        mode, kind, oid, size = meta.decode().split()
        row = {'path': path.decode('utf-8', 'surrogateescape'), 'type': kind, 'mode': mode, 'sha': oid}
        if size != '-':
            row['size'] = int(size)
        rows.append(row)
    return rows


def reconcile(root):
    root = Path(root)
    inventory = json.loads((root / INVENTORY).read_text(encoding='utf-8'))
    status = json.loads((root / STATUS).read_text(encoding='utf-8'))
    pilots = json.loads((root / PILOTS).read_text(encoding='utf-8'))
    head = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=root, text=True).strip()
    tree = subprocess.check_output(['git', 'rev-parse', 'HEAD^{tree}'], cwd=root, text=True).strip()
    history = census(root)
    inherited = {row['path']: row for row in history['rows']}
    by_path = {row['path']: row for row in status['artifacts']}
    if not any(row['id'] == UNASSIGNED for row in pilots['pilots']):
        pilots['pilots'].append({'id': UNASSIGNED, 'type': 'UNASSIGNED', 'status': 'DRAFT',
                                 'approval': 'PENDING', 'source_count': 0, 'contract_ref': None,
                                 'validator_ref': None, 'tests_ref': None})
    entries, artifacts = [], []
    for row in git_rows(root):
        entries.append(row)
        if row['type'] != 'blob':
            continue
        path, oid = row['path'], row['sha']
        previous = by_path.get(path)
        origin = inherited.get(path)
        if origin:
            current = dict(previous or {})
            current.update(path=path, blob_sha=oid, pilot_ref=origin['pilot_ref'],
                           semantic_candidate=origin['semantic_candidate'],
                           pilot_assignment='INHERITED')
        else:
            current = {'path': path, 'blob_sha': oid, 'semantic_candidate': 'UNASSIGNED',
                       'pilot_ref': UNASSIGNED, 'pilot_assignment': 'NO_HISTORICAL_IDENTITY'}
            if previous and previous.get('aliases'):
                current['aliases'] = previous['aliases']
            if previous and previous.get('human_review'):
                current['human_review'] = previous['human_review']
            if previous and previous.get('approved_by'):
                current['approved_by'] = previous['approved_by']
        changed = previous and previous.get('blob_sha') != oid
        identity_changed = previous and (
            previous.get('pilot_ref') != current.get('pilot_ref')
            or previous.get('semantic_candidate') != current.get('semantic_candidate')
        )
        stages, fingerprints = reset_changed_evidence(
            previous,
            status['stages'],
            changed_blob=bool(changed),
            changed_identity=bool(identity_changed),
        )
        current['stages'] = stages
        current['stage_fingerprints'] = fingerprints
        kept = carried_evidence(previous, changed=bool(changed or identity_changed))
        current.pop('evidence', None)
        if kept:
            current['evidence'] = kept
        artifacts.append(current)
    files = sum(row['type'] == 'blob' for row in entries)
    directories = sum(row['type'] == 'tree' for row in entries)
    gitlinks = sum(row['type'] == 'commit' for row in entries)
    inventory = dict(inventory, commit=head, tree_sha=tree,
                     counts={'total': len(entries), 'files': files, 'directories': directories,
                             'gitlinks': gitlinks},
                     entries=entries)
    counts = Counter(row['pilot_ref'] for row in artifacts)
    scope = {key: value for key, value in history.items() if key != 'rows'}
    scope['rows'] = history['rows']
    status = dict(status, source_commit=head, artifacts=artifacts, historical_scope=scope)
    pilots = dict(pilots, source_commit=head,
                  pilots=[dict(row, source_count=counts[row['id']]) for row in pilots['pilots']])
    return {'inventory': inventory, 'status': status, 'pilots': pilots, 'head': head}


def write_all(contents):
    """Replace several files as one unit: stage all, then swap; restore every original on failure."""
    originals = {target: target.read_bytes() if target.exists() else None for target in contents}
    staged = {target: target.with_name(target.name + '.tmp') for target in contents}
    try:
        for target, data in contents.items():
            staged[target].write_bytes(data)
        for target in contents:
            staged[target].replace(target)
    except OSError:
        for target, data in originals.items():
            if data is None:
                target.unlink(missing_ok=True)
            else:
                target.write_bytes(data)
        raise
    finally:
        for temporary in staged.values():
            temporary.unlink(missing_ok=True)


def apply(root):
    from validators.inventory_checkpoints import inventory_fingerprints
    from validators.validate_registers import validate
    root = Path(root)
    documents = reconcile(root)
    errors = validate(documents['inventory'], documents['status'], documents['pilots'])
    if errors:
        return {'applied': False, 'errors': errors}
    def encode(key):
        return (json.dumps(documents[key], ensure_ascii=False, indent=2) + '\n').encode('utf-8')

    # Fingerprints depend on the exact inventory bytes, so they follow every rewrite of it.
    raw = encode('inventory')
    expected = inventory_fingerprints(documents['inventory'], documents['status'], raw)
    documents['status']['artifacts'] = [
        dict(row, stage_fingerprints=dict(row.get('stage_fingerprints') or {}, inventory=expected[row['path']]))
        for row in documents['status']['artifacts']]
    write_all({root / path: raw if key == 'inventory' else encode(key)
               for path, key in ((INVENTORY, 'inventory'), (STATUS, 'status'), (PILOTS, 'pilots'))})
    return {'applied': True, 'errors': [], 'head': documents['head'],
            'artifacts': len(documents['status']['artifacts'])}
