"""M02 G04/G07/G08: one candidate destination for every (branch, path) occurrence."""
import base64
from collections import Counter
from commit_divergence import git
from tree_inventory import inventory
from ownership import classify_path


def files(repo, commit):
    return {base64.b64decode(r['path_b64']).decode('utf-8', 'surrogateescape'): r
            for r in inventory(repo, commit)['entries'] if r['type'] != 'tree'}


def history_objects(repo, commit):
    out = git(repo, 'rev-list', '--objects', '--no-object-names', commit)[1]
    return set(out.decode().split())


def build(repo, branches, target='ChuchuBeleza'):
    """branches: {name: commit}. No row ever authorises deletion."""
    if 'main' in branches or target == 'main':
        raise ValueError('EXCLUDED_BRANCH')
    main = files(repo, branches[target])
    by_blob = {}
    for path, row in sorted(main.items()):
        by_blob.setdefault(row['sha'], []).append(path)
    history = history_objects(repo, branches[target])
    rows = []
    for branch, commit in sorted(branches.items()):
        for path, row in sorted(files(repo, commit).items()):
            current = main.get(path)
            destination = []
            if current and current['sha'] == row['sha'] and current['mode'] == row['mode']:
                action, reason, destination = 'PRESERVE', 'SAME_PATH_AND_CONTENT_IN_TARGET', [path]
            elif row['sha'] in by_blob:
                action, reason, destination = 'DUPLICATE', 'SAME_CONTENT_IN_TARGET', by_blob[row['sha']]
            elif row['sha'] in history:
                action, reason = 'ARCHIVE', 'CONTENT_ONLY_IN_TARGET_HISTORY'
            elif current:
                action, reason, destination = 'HOLD', 'SAME_PATH_DIVERGENT_CONTENT', [path]
            else:
                action, reason = 'INCORPORATE', 'CONTENT_ABSENT_FROM_TARGET'
            rows.append({'branch': branch, 'commit': commit, 'path': path, 'blob_sha': row['sha'],
                         'mode': row['mode'], 'classification': action, 'reason': reason,
                         'destination': destination, 'ownership': classify_path(path, branch),
                         'review': 'PENDING', 'deletion_authorized': False})
    return rows


def prove(repo, branches, rows):
    """Reverse check: every occurrence in every branch has exactly one row."""
    expected = Counter((b, p, r['sha']) for b, c in branches.items() for p, r in files(repo, c).items())
    observed = Counter((r['branch'], r['path'], r['blob_sha']) for r in rows)
    missing, extra = expected - observed, observed - expected
    return {'occurrences': sum(expected.values()), 'rows': len(rows),
            'without_destination': sorted(map(list, missing)), 'unexpected': sorted(map(list, extra)),
            'complete': not missing and not extra}
