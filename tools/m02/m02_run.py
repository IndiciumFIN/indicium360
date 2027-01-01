"""Run M02 I01-I10 over one consistent snapshot of a remote. Read-only towards the remote."""
import argparse, base64, hashlib, json, os, re, sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from branch_backup import backup, run
from branch_census import census, changes
from commit_divergence import compare, git
from dependency_extraction import extract
from dependency_graph import analyze
from disposition import build, files, prove
from format_validation import manifest, validate
from identity import path_collisions, resolve_aliases
from secret_scan import scan


def dump(path, document):
    path.write_text(json.dumps(document, indent=1, sort_keys=True, ensure_ascii=True) + '\n')


def execute(remote, output, pinned=None):
    output = Path(output).resolve()
    output.mkdir(parents=True, exist_ok=False)
    mirror = output / 'mirror.git'
    run('init', '--bare', '--initial-branch=ChuchuBeleza', mirror)
    run('-C', mirror, 'fetch', '--no-tags', '--no-recurse-submodules', '--', remote,
        'refs/heads/*:refs/heads/*', '^refs/heads/main')
    if run('-C', mirror, 'for-each-ref', 'refs/heads/main'):
        raise ValueError('EXCLUDED_REF_IN_MIRROR')
    remote_snapshot = census(str(mirror), isolated=True)
    operational_ref = 'refs/heads/ChuchuBeleza'
    if pinned:
        if not re.fullmatch(r'[0-9a-f]{40}', pinned):
            raise ValueError('INVALID_OPERATIONAL_SHA')
        observed = remote_snapshot['branches'][operational_ref]
        git(mirror, 'fetch', '--no-tags', '--no-recurse-submodules', '--', remote, pinned,
            allowed=(0, 128))
        rc, kind = git(mirror, 'cat-file', '-t', pinned, allowed=(0, 128))
        if rc != 0 or kind.strip() != b'commit':
            raise ValueError('MISSING_OPERATIONAL_COMMIT')
        if git(mirror, 'merge-base', '--is-ancestor', pinned, observed, allowed=(0, 1))[0] != 0:
            raise ValueError('OPERATIONAL_HISTORY_DIVERGED')
        run('-C', mirror, 'update-ref', operational_ref, pinned, observed)
    snapshot = census(str(mirror), isolated=True)
    dump(output / 'operational-snapshot.json', {'pinned': pinned,
         'observed_remote': remote_snapshot['branches'][operational_ref],
         'effective': snapshot['branches'][operational_ref]})
    branches = {ref[len('refs/heads/'):]: sha for ref, sha in snapshot['branches'].items()}
    gates = {}

    def gate(name, ok, evidence, hold=None):
        # ok=False is an integrity failure; hold is work that still needs a person.
        gates[name] = {'status': 'FAIL' if not ok else 'HOLD' if hold else 'PASS_CANDIDATE',
                       'evidence': evidence, 'hold': hold}

    dump(output / 'g01-census.json', snapshot)
    gate('G01_census', True, {'branches': len(branches), 'sha256': snapshot['sha256']})

    inventories = {name: files(mirror, sha) for name, sha in branches.items()}
    dump(output / 'g02-inventory.json', {n: {p: [r['mode'], r['sha'], r['size']] for p, r in i.items()}
                                         for n, i in inventories.items()})
    occurrences = sum(map(len, inventories.values()))
    gate('G02_inventory', True, {'occurrences': occurrences})

    divergence = {n: compare(mirror, branches['ChuchuBeleza'], s) for n, s in branches.items() if n != 'ChuchuBeleza'}
    dump(output / 'g03-divergence.json', divergence)
    gate('G03_history', True, {n: {'relation': d['relation'], 'exclusive_commits': d['ahead'],
                                   'target_only_commits': d['behind']} for n, d in divergence.items()})

    rows = build(mirror, branches)
    dump(output / 'g04-disposition.json', rows)
    counts = Counter(r['classification'] for r in rows)
    pending = counts['HOLD'] + counts['INCORPORATE']
    gate('G04_classification', True, dict(counts), f'{pending} occurrences need a merge decision' if pending else None)

    cache, results, sums = {}, {}, {}
    for name, entries in inventories.items():
        def read(path, entries=entries):
            return git(mirror, 'cat-file', 'blob', entries[path]['sha'])[1]
        for path, row in entries.items():
            key = (path.rsplit('.', 1)[-1].lower(), row['sha'])
            if row['type'] == 'blob' and key not in cache:
                cache[key] = validate(path, read(path))
            results.setdefault(name, {})[path] = cache.get(key, 'HOLD_SUBMODULE')
        sums[name] = manifest({p: r for p, r in entries.items() if r['type'] == 'blob'}, read)
    dump(output / 'g05-formats.json', {'results': results, 'manifests': sums})
    totals = Counter(cache.values())
    bad_sums = sorted({f"{n}:{m['manifest']}" for n, ms in sums.items() for m in ms if m['status'] == 'FAIL'})
    gate('G05_artifacts', True, {'unique_artifacts': dict(totals), 'failing_manifests': bad_sums},
         'syntax findings, failing manifests or unsupported formats' if set(totals) - {'PASS'} or bad_sums else None)

    graphs = {}
    for name, sha in branches.items():
        found = extract(mirror, sha)
        graph = analyze(mirror, sha, found['declarations'])
        graphs[name] = {'edges': found['edges'], 'unresolved': found['unresolved'], 'skipped': found['skipped'],
                        'cycles': [[base64.b64decode(n).decode('utf-8', 'backslashreplace') for n in c]
                                   for c in graph['cycle_components']]}
    dump(output / 'g06-dependencies.json', graphs)
    broken = sum(len(g['unresolved']) for g in graphs.values())
    cycles = sum(len(g['cycles']) for g in graphs.values())
    gate('G06_dependencies', True, {n: {'edges': len(g['edges']), 'unresolved': len(g['unresolved']),
                                        'cycles': len(g['cycles'])} for n, g in graphs.items()},
         'static literal references only; dynamic imports not covered'
         + (f'; {broken} unresolved, {cycles} cycles' if broken or cycles else ''))

    # Same content under another path is an alias candidate relative to the operational branch.
    pairs = [(r['path'], r['destination'][0]) for r in rows
             if r['classification'] == 'DUPLICATE' and len(r['destination']) == 1]
    aliases = resolve_aliases(pairs)
    collisions = {n: c for n, i in inventories.items() if (c := path_collisions(i))}
    dump(output / 'g07-identity.json', {'aliases': aliases, 'path_collisions': collisions})
    gate('G07_identity', True, {'aliases': len(aliases['resolved']), 'alias_conflicts': len(aliases['conflicts']),
                                'alias_cycles': len(aliases['cycles']), 'branches_with_collisions': sorted(collisions)},
         'alias equivalence needs semantic review' if pairs or collisions else None)

    proof = prove(mirror, branches, rows)
    dump(output / 'g08-proof.json', proof)
    gate('G08_no_loss', proof['complete'], {'occurrences': proof['occurrences'], 'rows': proof['rows'],
                                           'without_destination': len(proof['without_destination'])})

    saved = backup(str(mirror), output / 'branches.bundle', isolated=True)
    dump(output / 'g09-backup.json', saved)
    gate('G09_backup', saved['branches'] == snapshot['branches'],
         {'sha256': saved['sha256'], 'restored_branches': len(saved['trees']), 'tags': len(saved['tags'])},
         'bundle is a workflow artifact with limited retention; external copy, LFS and GitHub metadata not covered')

    secrets = scan(mirror)
    dump(output / 'security.json', secrets)
    gate('SEC_credentials', not secrets['findings'], {'blobs': secrets['blobs_scanned'],
                                                      'findings': len(secrets['findings'])})

    drift = changes(remote_snapshot['branches'], census(remote, isolated=True)['branches'])
    gate('G10_closure', not any(drift.values()) and all(g['status'] != 'FAIL' for g in gates.values()),
         {'remote_changes_during_run': drift}, 'formal closure requires M01 closed, human review and official EXECs')

    report = {'module': 'M02', 'snapshot_sha256': snapshot['sha256'], 'branches': branches, 'gates': gates,
              'formal_closure': False, 'deletion_authorized': False, 'publication_authorized': False}
    report['files'] = {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                       for p in sorted(output.iterdir()) if p.is_file()}
    dump(output / 'report.json', report)
    return report


def summary(report):
    lines = ['# M02 candidate run', '', '| Gate | Status | Note |', '|---|---|---|']
    lines += [f"| {n} | {g['status']} | {g['hold'] or ''} |" for n, g in report['gates'].items()]
    lines += ['', 'Formal closure: **no**. Deletion authorized: **no**.']
    return '\n'.join(lines) + '\n'


def operational_pin(env):
    """A PR merge SHA is not an operational branch commit."""
    if env.get('GITHUB_ACTIONS') != 'true':
        return None
    if env.get('GITHUB_EVENT_NAME') == 'pull_request':
        event = json.loads(Path(env['GITHUB_EVENT_PATH']).read_bytes())
        base = event['pull_request']['base']
        if base['ref'] != 'ChuchuBeleza':
            raise ValueError('INVALID_OPERATIONAL_BASE')
        return base['sha']
    if env.get('GITHUB_REF') != 'refs/heads/ChuchuBeleza':
        raise ValueError('INVALID_OPERATIONAL_REF')
    return env['GITHUB_SHA']


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('remote')
    parser.add_argument('output')
    args = parser.parse_args()
    pinned = operational_pin(os.environ)
    result = execute(args.remote, args.output, pinned=pinned)
    (Path(args.output) / 'summary.md').write_text(summary(result))
    print(summary(result))
    raise SystemExit(1 if any(g['status'] == 'FAIL' for g in result['gates'].values()) else 0)
