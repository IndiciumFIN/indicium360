"""Read-only consolidation evidence. No merge, approval or deletion."""
import argparse
import hashlib
import json
import subprocess
from pathlib import Path
from disposition import build, prove, files

def retirement_queue(mirror, branches, target, rows):
    """Conservative triage; never delete or infer approval from content similarity."""
    from collections import Counter
    result = []
    for name, commit in sorted(branches.items()):
        if name == target:
            continue
        counts = Counter(row['classification'] for row in rows if row['branch'] == name)
        ancestor = subprocess.run(['git', '-C', str(mirror), 'merge-base',
            '--is-ancestor', commit, branches[target]], timeout=120).returncode
        if ancestor not in (0, 1):
            raise ValueError('ANCESTRY_CHECK_FAILED')
        protected = name in ('main', 'test/efx-pilots', 'ChuchuBeleza')
        holds = ['EXTERNAL_BACKUP_AND_METADATA_UNVERIFIED', 'EXPLICIT_AUTHORIZATION_REQUIRED']
        if protected:
            holds.append('PROTECTED_SCOPE')
        if ancestor:
            holds.append('HISTORY_NOT_ABSORBED')
        if any(k != 'PRESERVE' for k in counts):
            holds.append('NONEXACT_PATH_MODE_CONTENT')
        result.append({'branch': name, 'source_commit': commit,
            'target_commit': branches[target], 'classification_counts': dict(sorted(counts.items())),
            'ancestry_verified': ancestor == 0, 'holds': holds,
            'priority': 'REVIEW_FIRST' if not protected and ancestor == 0 and
                set(counts) <= {'PRESERVE'} else 'HOLD_RECONCILIATION',
            'deletion_authorized': False})
    return result


def execute(source, output, target='claude/efx-m02'):
    source, output = Path(source), Path(output)
    report = json.loads((source / 'report.json').read_text())
    branches = report['branches']
    mirror = source / 'mirror.git'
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
    save('retirement-queue.json', retirement_queue(mirror, branches, target, rows))
    # Reuse the existing selective planner, pinned to the same census.
    from selective_plan import propose, verify, stage_additions
    from collections import Counter
    plans = []
    staged = []
    for name, commit in sorted(branches.items()):
        if name == target:
            continue
        plan = propose(mirror, base, commit)
        if not verify(mirror, plan, base, commit):
            raise ValueError('NONDETERMINISTIC_SELECTIVE_PLAN')
        filename = hashlib.sha256(name.encode()).hexdigest() + '.plan.json'
        save(filename, plan)
        candidate = stage_additions(mirror, plan, base, commit)
        staged.append({'branch': name, **candidate})
        plans.append({'branch': name, 'source_commit': commit, 'target_commit': base,
                      'file': filename, 'plan_sha256': plan['sha256'],
                      'actions': dict(sorted(Counter(r['action'] for r in plan['rows']).items())),
                      'apply_authorized': False})
    save('selective-plan-index.json', plans)
    save('candidate-tree-index.json', staged)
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
    parser.add_argument('--target', default='claude/efx-m02')
    args = parser.parse_args()
    execute(args.source, args.output, args.target)
