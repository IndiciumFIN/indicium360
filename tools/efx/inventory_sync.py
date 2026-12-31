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
            current = dict(previous or {})
            current.update(path=path, blob_sha=oid, semantic_candidate='UNASSIGNED',
                           pilot_ref=UNASSIGNED, pilot_assignment='NO_HISTORICAL_IDENTITY')
        changed = previous and previous.get('blob_sha') not in (None, oid)
        if changed or not (previous or {}).get('stages'):
            stages = {stage: 'DONE' if stage == 'inventory' else 'PENDING' for stage in status['stages']}
        else:
            stages = previous['stages']
        current['stages'] = stages
        if changed:
            current['stage_fingerprints'] = {}
            # Existing metadata is retained for review; a changed blob is not accepted evidence.
            current['ownership_evidence_status'] = 'REVIEW_CHANGED_BLOB'
        artifacts.append(current)
    files = sum(row['type'] == 'blob' for row in entries)
    directories = sum(row['type'] == 'tree' for row in entries)
    inventory = dict(inventory, ref='ChuchuBeleza', commit=head, tree_sha=tree,
                     snapshot_semantics='OBSERVED_INPUT_TREE_NOT_SELF_REFERENTIAL',
                     counts={'total': files + directories, 'files': files, 'directories': directories},
                     entries=entries)
    counts = Counter(row['pilot_ref'] for row in artifacts)
    scope = {key: value for key, value in history.items() if key != 'rows'}
    scope['rows'] = history['rows']
    retired = { (row['path'], row['blob_sha']): row for row in status.get('retired_operational_artifacts', [])}
    present = {row['path'] for row in artifacts}
    for path, previous in by_path.items():
        if path not in present:
            retired[(path, previous['blob_sha'])] = dict(previous, disposition='REMOVED_FROM_OPERATIONAL_TREE',
                                                        disposition_exec='EXEC-000072', primary_exec='EXEC-000072',
                                                        activity_ref='EXEC-000072',
                                                        deletion_authorized=False)
    status = dict(status, source_commit=head, artifacts=artifacts, historical_scope=scope,
                  retired_operational_artifacts=[retired[key] for key in sorted(retired)])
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


def apply(root, output, ownership=None):
    from validators.inventory_checkpoints import inventory_fingerprints
    from validators.validate_registers import validate
    root = Path(root)
    output = Path(output).resolve()
    if output == root.resolve() or root.resolve() in output.parents:
        raise ValueError('CANDIDATE_OUTPUT_MUST_BE_OUTSIDE_REPOSITORY')
    documents = reconcile(root)
    if ownership is not None:
        if ownership['status'] != 'CANDIDATE_MAPPING_COMPLETE':
            return {'applied': False, 'errors': ['HOLD_OWNERSHIP_MAPPING'], 'canonical_writeback': False}
        if ownership['source_commit'] != documents['head']:
            raise ValueError('OWNERSHIP_SNAPSHOT_MISMATCH')
        owned = {row['path']: row for row in ownership['artifacts']}
        for row in documents['status']['artifacts']:
            link = owned[row['path']]
            if link['blob_sha'] != row['blob_sha']:
                raise ValueError('OWNERSHIP_BLOB_MISMATCH')
            row.update(primary_exec=link['primary_exec'], activity_ref=link['activity_ref'],
                       ownership_status=link['status'], consumer_execs=link['consumer_execs'])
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
    from tools.efx.official_linkage import build as build_linkage
    from tools.efx.counter import reconcile as reconcile_counter
    from tools.efx.executors import Repo, MASTER
    linked = build_linkage(root)
    repo = Repo(root)
    master = dict(repo.json(MASTER))
    master['artifact_execution_coverage_candidate'] = {'source_commit': documents['head'],
        'counts': ownership['counts'] if ownership else {}, 'formal_closure': False}
    linked['artifact_execution_coverage_candidate'] = ownership
    counter = reconcile_counter(repo)
    counter['artifact_execution_coverage_candidate'] = master['artifact_execution_coverage_candidate']
    outputs = {output / ('candidate-' + key + '.json'): raw if key == 'inventory' else encode(key)
               for key in ('inventory', 'status', 'pilots')}
    for key, data in (('activity-linkage', linked), ('master-plan', master), ('counter', counter)):
        outputs[output / ('candidate-' + key + '.json')] = (json.dumps(data, ensure_ascii=False, indent=2) + '\n').encode('utf-8')
    output.mkdir(parents=True, exist_ok=True)
    write_all(outputs)
    return {'applied': True, 'errors': [], 'head': documents['head'],
            'artifacts': len(documents['status']['artifacts']), 'canonical_writeback': False,
            'counter_status': counter['status'], 'counter_delta': counter['delta']}
