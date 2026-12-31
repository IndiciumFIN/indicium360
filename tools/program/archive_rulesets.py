"""Prepare immutable archive copies of superseded EFX ruleset manifests."""
import hashlib
import json
import os
import subprocess
from pathlib import Path

SOURCES = {
    '.github/rulesets/EFX-RS-001-BRANCH-FREEZE.json': (
        '2e2b02f252e1edbd9d15b547c48dbc535529ab2f',
        '40756e34499f98671a0fac2e04816c57ce11903e',
    ),
    '.github/rulesets/EFX-RS-002-UPDATE-FREEZE.json': (
        '43d8c1f07de79f28f299a01c8036e7ff04dc8b36',
        'bd7bad26ef56b88621ce2aed4a74b6bd53f8848a',
    ),
    '.github/rulesets/EFX-RS-003-DELETION-PROTECTION.json': (
        'dd466d800e82f8f595cabdf08b069397623f3a8a',
        'e10ce2dfb5c122528946016c168b9c1335bf5141',
    ),
    '.github/rulesets/EFX-RS-004-MAIN-ISOLATION.json': (
        '8afab4026fdf59248c9ce323605d2bf98db61c7f',
        'fe1d570d978e6a73fc8123455137d8750aa6c8b2',
    ),
}
ARCHIVE_DIR = Path('.github/rulesets/archive')
INDEX_PATH = ARCHIVE_DIR / 'index.json'


def _git(root, *args):
    return subprocess.check_output(['git', '-C', str(root), *args])


def archive(root):
    root = Path(root).resolve()
    archive_dir = root / ARCHIVE_DIR
    if archive_dir.is_symlink():
        raise ValueError('ARCHIVE_DIRECTORY_SYMLINK')
    archive_dir.mkdir(parents=True, exist_ok=True)

    entries = []
    changed = False
    for source_path, (commit, expected_blob) in sorted(SOURCES.items()):
        actual_blob = _git(root, 'rev-parse', f'{commit}:{source_path}').decode().strip()
        if actual_blob != expected_blob:
            raise ValueError('ARCHIVE_SOURCE_BLOB_MISMATCH:' + source_path)
        content = _git(root, 'show', f'{commit}:{source_path}')
        name = Path(source_path).name
        archive_path = ARCHIVE_DIR / f'{name[:-5]}.{commit[:7]}.json'
        destination = root / archive_path
        if destination.is_symlink():
            raise ValueError('ARCHIVE_FILE_SYMLINK:' + str(archive_path))
        if destination.exists():
            if destination.read_bytes() != content:
                raise ValueError('ARCHIVE_FILE_COLLISION:' + str(archive_path))
        else:
            destination.write_bytes(content)
            changed = True
        entries.append({
            'source_path': source_path,
            'source_commit': commit,
            'source_blob_sha1': expected_blob,
            'archive_path': archive_path.as_posix(),
            'content_sha256': hashlib.sha256(content).hexdigest(),
        })

    index = {
        'version': '1.0.0',
        'purpose': 'Historical ruleset snapshots; not active ruleset manifests.',
        'entries': entries,
    }
    index_bytes = (json.dumps(index, ensure_ascii=False, indent=2, sort_keys=True) + '\n').encode()
    index_file = root / INDEX_PATH
    if index_file.is_symlink():
        raise ValueError('ARCHIVE_INDEX_SYMLINK')
    if index_file.exists():
        if index_file.read_bytes() != index_bytes:
            raise ValueError('ARCHIVE_INDEX_COLLISION')
    else:
        index_file.write_bytes(index_bytes)
        changed = True
    return changed


def main():
    changed = archive(Path.cwd())
    output = os.getenv('GITHUB_OUTPUT')
    if output:
        with open(output, 'a', encoding='utf-8') as handle:
            handle.write(f'has_changes={str(changed).lower()}\n')
    print(json.dumps({'archive_prepared': True, 'has_changes': changed}, sort_keys=True))


if __name__ == '__main__':
    main()
