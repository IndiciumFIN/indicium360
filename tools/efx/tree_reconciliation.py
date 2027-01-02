"""Fail-closed reconciliation of the complete Git tree with canonical registers."""
import argparse
import json
import subprocess
from pathlib import Path

from tools.efx import intelligence
from tools.efx.inventory_sync import INVENTORY, PILOTS, STATUS, git_rows
from validators.validate_registers import validate as validate_registers

OWNERSHIP = intelligence.OWNERSHIP


def _git(root, *args):
    return subprocess.check_output(['git', *args], cwd=root, stderr=subprocess.PIPE)


def _document(root, ref, path):
    return json.loads(_git(root, 'show', f'{ref}:{path}'))


def _mapping(rows):
    return {row['path']: row for row in rows}


def _rows_match(left, right):
    keys = ('path', 'type', 'mode', 'sha', 'size')
    return all(left.get(key) == right.get(key) for key in keys)


def _counts(rows):
    return {
        'total': len(rows),
        'files': sum(row['type'] == 'blob' for row in rows),
        'directories': sum(row['type'] == 'tree' for row in rows),
        'gitlinks': sum(row['type'] == 'commit' for row in rows),
    }


def evaluate(source_rows, head_rows, inventory, status, pilots, ownership, changed_paths):
    source = _mapping(source_rows)
    head = _mapping(head_rows)
    entries = _mapping(inventory['entries'])
    blobs = {path: row for path, row in source.items() if row['type'] == 'blob'}
    work_rows = status['artifacts']
    work = _mapping(work_rows)
    owner_rows = ownership['files']
    owners = _mapping(owner_rows)

    duplicate_paths = {
        'inventory': len(entries) != len(inventory['entries']),
        'work_status': len(work) != len(work_rows),
        'ownership': len(owners) != len(owner_rows),
    }
    snapshot_mismatches = sorted(
        path for path in set(source) | set(entries)
        if path not in source or path not in entries or not _rows_match(source.get(path, {}), entries.get(path, {}))
    )
    tree_path_mismatches = sorted(set(source) ^ set(head))
    tree_type_mismatches = sorted(
        path for path in set(source) & set(head)
        if any(source[path].get(key) != head[path].get(key) for key in ('type', 'mode'))
    )
    disallowed_changes = sorted(set(changed_paths) - set(intelligence.MUTUAL))
    current_blob_paths = {path for path, row in head.items() if row['type'] == 'blob'}
    work_path_mismatches = sorted(set(blobs) ^ set(work))
    work_hash_mismatches = sorted(
        path for path in set(blobs) & set(work)
        if work[path].get('blob_sha') != blobs[path]['sha']
    )
    owner_extras = sorted(set(owners) - current_blob_paths)
    owner_gaps = sorted(current_blob_paths - set(owners))

    checks = {
        'inventory_matches_recorded_tree': not snapshot_mismatches and not duplicate_paths['inventory'],
        'head_tree_matches_recorded_paths': not tree_path_mismatches and not tree_type_mismatches,
        'only_mutual_registers_changed_since_snapshot': not disallowed_changes,
        'work_status_covers_every_blob': not work_path_mismatches and not duplicate_paths['work_status'],
        'work_status_hashes_match_snapshot': not work_hash_mismatches,
        'ownership_records_reference_existing_blobs': not owner_extras and not duplicate_paths['ownership'],
        'every_blob_has_declared_owner': not owner_gaps,
    }
    return {
        'checks': checks,
        'ok': all(checks.values()),
        'counts': {
            'recorded_tree': _counts(source_rows),
            'head_tree': _counts(head_rows),
            'work_status_records': len(work_rows),
            'ownership_records': len(owner_rows),
            'files_without_declared_owner': len(owner_gaps),
        },
        'gaps': {
            'inventory_snapshot_mismatches': snapshot_mismatches[:50],
            'head_path_mismatches': tree_path_mismatches[:50],
            'head_type_or_mode_mismatches': tree_type_mismatches[:50],
            'changes_outside_mutual_registers': disallowed_changes[:50],
            'work_status_path_mismatches': work_path_mismatches[:50],
            'work_status_hash_mismatches': work_hash_mismatches[:50],
            'duplicate_register_paths': [name for name, duplicate in duplicate_paths.items() if duplicate],
            'ownership_paths_not_in_tree': owner_extras[:50],
            'files_without_declared_owner': owner_gaps[:50],
        },
        'ownership_status': 'PASS' if not owner_gaps else 'HOLD_OWNER_ASSIGNMENT',
    }


def audit(root, head='HEAD'):
    root = Path(root)
    inventory = _document(root, head, INVENTORY)
    status = _document(root, head, STATUS)
    pilots = _document(root, head, PILOTS)
    ownership = _document(root, head, OWNERSHIP)
    source_commit = inventory.get('commit')
    if not isinstance(source_commit, str) or len(source_commit) != 40:
        raise ValueError('INVALID_INVENTORY_SOURCE_COMMIT')

    source_rows = git_rows(root, source_commit)
    head_rows = git_rows(root, head)
    tree_sha = _git(root, 'rev-parse', f'{source_commit}^{{tree}}').decode().strip()
    ancestor = subprocess.run(
        ['git', 'merge-base', '--is-ancestor', source_commit, head],
        cwd=root, capture_output=True,
    ).returncode == 0
    changed_paths = _git(root, 'diff', '--name-only', '-z', source_commit, head, '--')
    changed_paths = [path.decode('utf-8', 'surrogateescape') for path in changed_paths.split(b'\0') if path]

    report = evaluate(source_rows, head_rows, inventory, status, pilots, ownership, changed_paths)
    from tools.efx.delivery_matrix import REGISTER
    from tools.efx.executors import Repo
    matrix = {row['id']: row for row in _document(root, head, REGISTER)['executions']}
    ownership_allocation = intelligence.ownership_for(Repo(root), matrix)
    ownership_holds = {
        path: row['suggestions'] for path, row in ownership_allocation.items()
        if row['state'] == 'HOLD_REVIEW'
    }
    report['gaps']['files_without_declared_owner'] = sorted(ownership_holds)
    report['owner_candidates'] = ownership_holds
    report['counts']['files_without_declared_owner'] = len(ownership_holds)
    report['checks']['every_blob_has_declared_owner'] = not ownership_holds
    report['ownership_status'] = 'PASS' if not ownership_holds else 'HOLD_OWNER_ASSIGNMENT'
    report['ok'] = all(report['checks'].values())
    expected_counts = _counts(source_rows)
    internal_errors = []
    if not ancestor:
        internal_errors.append('INVENTORY_SOURCE_NOT_ANCESTOR')
    if inventory.get('tree_sha') != tree_sha:
        internal_errors.append('INVENTORY_TREE_SHA_MISMATCH')
    if inventory.get('counts') != expected_counts:
        internal_errors.append('INVENTORY_COUNTS_MISMATCH')
    if status.get('source_commit') != source_commit or pilots.get('source_commit') != source_commit:
        internal_errors.append('REGISTER_SOURCE_COMMIT_MISMATCH')
    internal_errors.extend(validate_registers(inventory, status, pilots))
    report.update(head=head, inventory_commit=source_commit, inventory_tree_sha=tree_sha,
                  internal_errors=sorted(set(internal_errors)))
    report['ok'] = report['ok'] and not report['internal_errors']
    report['status'] = 'PASS' if report['ok'] else 'FAIL'
    return report


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--head', default='HEAD')
    parser.add_argument('--output')
    args = parser.parse_args()
    report = audit(Path.cwd(), args.head)
    serialized = json.dumps(report, ensure_ascii=False, indent=2) + '\n'
    if args.output:
        output = Path(args.output)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(serialized, encoding='utf-8')
    print(serialized, end='')
    return 0 if report['ok'] else 2


if __name__ == '__main__':
    raise SystemExit(main())
