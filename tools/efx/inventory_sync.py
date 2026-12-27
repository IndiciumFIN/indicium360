"""Align the inventory and work-status fingerprints with the git tree.

New rows stay at candidate classification. Human approval stays pending.
"""
import json
import subprocess
from collections import Counter
from pathlib import Path

INVENTORY = 'MAIN-INVENTORY.json'
STATUS = 'registers/work-status/r.w.artifact-work-status.register.json'
PILOTS = 'registers/pilot-registry.v0.2.0.json'


def git_rows(root):
    raw = subprocess.check_output(['git', 'ls-tree', '-r', '-t', '-l', '-z', 'HEAD'], cwd=root)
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
    rows = git_rows(root)
    by_path = {row['path']: row for row in status['artifacts']}
    suffix_types = {}
    for row in status['artifacts']:
        suffix_types.setdefault(Path(row['path']).suffix.lower(), Counter())[row['semantic_candidate']] += 1
    pilots_by_type = {}
    for pilot in pilots['pilots']:
        pilots_by_type.setdefault(pilot['type'], pilot['id'])
    fallback = next(iter(pilots_by_type))
    entries = []
    artifacts = []
    for row in rows:
        path, kind, oid = row['path'], row['type'], row['sha']
        entries.append(row)
        if kind != 'blob':
            continue
        current = by_path.get(path)
        if current:
            current = dict(current)
            current['blob_sha'] = oid
            semantic = current['semantic_candidate']
            pilot_ref = current['pilot_ref']
        else:
            ranked = suffix_types.get(Path(path).suffix.lower())
            semantic = ranked.most_common(1)[0][0] if ranked else fallback
            if semantic not in pilots_by_type:
                semantic = fallback
            pilot_ref = pilots_by_type[semantic]
            current = {'path': path, 'blob_sha': oid, 'semantic_candidate': semantic,
                       'pilot_ref': pilot_ref,
                       'stages': {stage: 'DONE' if stage == 'inventory' else 'PENDING'
                                  for stage in status['stages']}}
        artifacts.append(current)
    files = sum(row['type'] == 'blob' for row in entries)
    directories = sum(row['type'] == 'tree' for row in entries)
    inventory = dict(inventory, commit=head, tree_sha=tree,
                     counts={'total': files + directories, 'files': files, 'directories': directories},
                     entries=entries)
    status = dict(status, source_commit=head, artifacts=artifacts)
    counts = Counter(row['pilot_ref'] for row in artifacts)
    pilots = dict(pilots, source_commit=head,
                  pilots=[dict(row, source_count=counts[row['id']]) for row in pilots['pilots']])
    return {'inventory': inventory, 'status': status, 'pilots': pilots, 'head': head}


def apply(root):
    from validators.validate_registers import validate
    root = Path(root)
    documents = reconcile(root)
    errors = validate(documents['inventory'], documents['status'], documents['pilots'])
    if errors:
        return {'applied': False, 'errors': errors}
    for path, key in ((INVENTORY, 'inventory'), (STATUS, 'status'), (PILOTS, 'pilots')):
        target = root / path
        target.write_text(json.dumps(documents[key], ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return {'applied': True, 'errors': [], 'head': documents['head'],
            'artifacts': len(documents['status']['artifacts'])}
