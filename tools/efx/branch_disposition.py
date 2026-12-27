"""Prepare a disposition for every fetched branch. Deletion stays unauthorized."""
import subprocess

PRESERVE = {'main', 'ChuchuBeleza'}


def dispositions(repo):
    raw = repo.git('for-each-ref', '--format=%(refname:short)', 'refs/heads', 'refs/remotes/origin').decode().split()
    names = sorted({(name.split('/', 1)[-1] if name.startswith('origin/') else name)
                    for name in raw if name and name != 'origin' and not name.endswith('/HEAD')})
    rows = []
    for name in names:
        if name in PRESERVE:
            status = 'PRESERVE'
            ancestor = None
        else:
            probe = subprocess.run(['git', 'merge-base', '--is-ancestor', name, 'HEAD'],
                                   cwd=repo.root, capture_output=True)
            if probe.returncode == 0:
                status, ancestor = 'CANDIDATE_EXCLUSION', True
            elif probe.returncode == 1:
                status, ancestor = 'HOLD_NOT_ANCESTOR', False
            else:
                status, ancestor = 'HOLD_NOT_FETCHED', None
        rows.append({'branch': name, 'status': status, 'ancestor': ancestor,
                     'deletion_authorized': False, 'formal_closure': False})
    return rows
