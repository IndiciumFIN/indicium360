"""Separate the historical artifact population from the operational tree.

The baseline is the last register before the operational sync replaced it.
Nothing here restores a file, certifies a disposition or authorizes deletion.
"""
import json
import subprocess

BASELINE = '7619f626925050e068cc48960fa715b7d15bfb10'
REGISTER = 'registers/work-status/r.w.artifact-work-status.register.json'
LABELS = {'REUSED': 'aproveitado', 'REPLACED': 'substituido', 'ARCHIVED': 'arquivado', 'PENDING': 'pendente'}
UNASSIGNED = 'PIL-UNASSIGNED'


def _git(root, *args):
    return subprocess.check_output(['git', '-C', str(root), *args])


def _blobs(root, revision):
    raw = _git(root, 'ls-tree', '-r', '-z', revision)
    rows = {}
    for entry in filter(None, raw.split(b'\0')):
        meta, path = entry.split(b'\t', 1)
        _mode, kind, oid = meta.decode().split()
        if kind == 'blob':
            rows[path.decode('utf-8', 'surrogateescape')] = oid
    return rows


def census(root):
    document = json.loads(_git(root, 'show', BASELINE + ':' + REGISTER))
    historical = document['artifacts']
    if len(historical) != 507:
        raise ValueError('HISTORICAL_BASELINE_CHANGED')
    source = document['source_commit']
    baseline_tree = _blobs(root, source)
    operational = _blobs(root, 'HEAD')
    rows = []
    for artifact in historical:
        path, blob = artifact['path'], artifact['blob_sha']
        current = operational.get(path)
        recorded = baseline_tree.get(path)
        if current == blob:
            disposition = 'REUSED'
        elif current:
            disposition = 'REPLACED'
        elif recorded == blob:
            disposition = 'ARCHIVED'
        else:
            disposition = 'PENDING'
        rows.append({'path': path, 'blob_sha': blob, 'pilot_ref': artifact.get('pilot_ref'),
                     'semantic_candidate': artifact.get('semantic_candidate'),
                     'disposition': disposition, 'label': LABELS[disposition],
                     'deletion_authorized': False})
    counts = {name: sum(row['disposition'] == name for row in rows) for name in LABELS}
    pilots = sorted({row['pilot_ref'] for row in rows if row['pilot_ref']})
    linked = sorted({row['pilot_ref'] for row in rows if row['pilot_ref']})
    return {'baseline_commit': BASELINE, 'historical_source_commit': source,
            'population': len(rows), 'counts': counts, 'rows': rows,
            'historical_pilots_with_artifacts': len(linked),
            'operational_overlap': sum(row['path'] in operational for row in rows),
            'dispensed': 0, 'certified': False, 'formal_closure': False,
            'canonical_writeback': False, 'restored': False,
            'pilots': pilots}
