"""Compare fetched branches with HEAD.

Exclusive content is a review item. This module never copies a file, never
deletes a branch and never treats a missing fetch as an empty difference.
"""
import subprocess

SEGREGATED = {'indicium360', 'plano/indicium360-recuperacao'}
EXPECTED = {
    'ChuchuBeleza', 'main', 'claude/efx-p0', 'claude/efx-m02', 'claude/efx-fixes-main',
    'test/efx-pilots', 'auto/efx/governanca-register', 'auto/efx/a-e12-01-limitacoes',
    'efx', 'plano/efx-controle-atividades-r7', 'plano/efx-testes-nativos',
    'plano/efx-homologacao', 'revert-3-plano/efx-controle-atividades-r7',
    'indicium360', 'plano/indicium360-recuperacao',
}


def _git(root, *args):
    return subprocess.check_output(['git', *args], cwd=root, stderr=subprocess.DEVNULL)


def _tree(root, ref):
    rows = {}
    for entry in filter(None, _git(root, 'ls-tree', '-r', '-z', '--full-tree', ref).split(b'\0')):
        meta, path = entry.split(b'\t', 1)
        rows[path.decode('utf-8', 'surrogateescape')] = meta.split()[2].decode()
    return rows


def reconcile(root, base='HEAD'):
    base_tree = _tree(root, base)
    names = []
    for ref in _git(root, 'for-each-ref', '--format=%(refname)', 'refs/remotes/origin').decode().split():
        if ref and not ref.endswith('/HEAD'):
            names.append(ref.removeprefix('refs/remotes/origin/'))
    present = set(names)
    rows = []
    distinct = set()
    for name in sorted(present):
        other = _tree(root, f'origin/{name}')
        absent = [path for path in other if path not in base_tree]
        different = [path for path in other if path in base_tree and other[path] != base_tree[path]]
        segregated = name in SEGREGATED
        if not segregated:
            distinct.update((path, other[path]) for path in absent + different)
        if segregated:
            disposition = 'SEGREGATED'
        elif absent or different:
            disposition = 'REVIEW_REQUIRED'
        elif name == 'ChuchuBeleza':
            disposition = 'BASELINE'
        else:
            disposition = 'ALIGNED'
        rows.append({'branch': name, 'status': 'SEGREGATED' if segregated else 'EFX',
                     'files': len(other), 'path_absent': len(absent),
                     'same_path_different': len(different), 'disposition': disposition,
                     'deletion_authorized': False, 'copied': False})
    return {'baseline': base, 'expected_branches': sorted(EXPECTED),
            'fetched': sorted(present), 'missing': sorted(EXPECTED - present),
            'fetch': 'COMPLETE' if EXPECTED <= present else 'PARTIAL_FETCH',
            'branches': len(rows),
            'efx_branches': sum(row['status'] == 'EFX' for row in rows),
            'segregated': sorted(row['branch'] for row in rows if row['status'] == 'SEGREGATED'),
            'distinct_divergent': len(distinct), 'deletion_authorized': False,
            'copied': False, 'formal_closure': False, 'certified': False, 'rows': rows}
