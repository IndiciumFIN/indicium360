"""Read-only consolidation evidence. No merge, approval or deletion."""
import argparse
import hashlib
import json
import subprocess
from pathlib import Path
from disposition import build, prove, files

def execute(source, output):
    source, output = Path(source), Path(output)
    report = json.loads((source / 'report.json').read_text())
    branches = report['branches']
    mirror = source / 'mirror.git'
    target = 'claude/efx-m02'
    base = branches[target]
    output.mkdir(parents=True, exist_ok=False)
    rows = build(mirror, branches, target=target)
    proof = prove(mirror, branches, rows)
    if not proof['complete']:
        raise ValueError('Incomplete occurrence reconciliation')
    def save(name, data):
        (output / name).write_text(json.dumps(data, sort_keys=True, ensure_ascii=True, indent=2) + '\n')
    save('disposition.json', rows)
    save('coverage.json', proof)
    diffs = []
    for name, sha in sorted(branches.items()):
        if name == target:
            continue
        # Raw NUL-delimited metadata, not source text or secrets.
        data = subprocess.check_output(['git', '-C', str(mirror), 'diff',
            '--raw', '--no-abbrev', '-z', '--no-renames', base, sha], timeout=120)
        filename = hashlib.sha256(name.encode()).hexdigest() + '.diff.raw'
        (output / filename).write_bytes(data)
        diffs.append({'branch': name, 'commit': sha, 'file': filename,
                      'sha256': hashlib.sha256(data).hexdigest()})
    save('report.json', {'target': target, 'target_commit': base,
        'branches': branches, 'diffs': diffs, 'status': 'HOLD_REVIEW',
        'coverage_is_not_loss_proof': True, 'publication_authorized': False,
        'deletion_authorized': False, 'formal_closure': False})
    manifest = {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                for p in sorted(output.iterdir()) if p.is_file()}
    save('manifest.json', manifest)
    for name, digest in manifest.items():
        if hashlib.sha256((output / name).read_bytes()).hexdigest() != digest:
            raise ValueError('Manifest mismatch')
    return manifest

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source')
    parser.add_argument('output')
    args = parser.parse_args()
    execute(args.source, args.output)
