"""Classify identical blobs. Classification retains them; it does not delete them."""
from collections import defaultdict


def classify(tree):
    groups = defaultdict(list)
    for path, (_, oid) in tree.items():
        groups[oid].append(path)
    rows = []
    for oid, paths in sorted(groups.items()):
        if len(paths) < 2:
            continue
        rows.append({'blob': oid, 'paths': sorted(paths), 'disposition': 'RETAIN',
                     'reason': 'IDENTICAL_BLOB_DISTINCT_PATH', 'deletion_authorized': False,
                     'formal_closure': False})
    return rows
