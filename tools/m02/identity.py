"""M02 I05/I06: alias resolution and identity collisions. Never overwrites or deletes."""
import unicodedata
from collections import defaultdict


def resolve_aliases(pairs):
    """pairs: iterable of (alias, canonical). Returns resolved map plus conflicts and cycles."""
    direct = defaultdict(set)
    for alias, canonical in pairs:
        if not alias or not canonical:
            raise ValueError('EMPTY_IDENTITY')
        if alias != canonical:
            direct[alias].add(canonical)
    conflicts = {a: sorted(c) for a, c in sorted(direct.items()) if len(c) > 1}
    resolved, cycles = {}, set()
    for alias in sorted(direct):
        chain, node = [], alias
        while node in direct and node not in conflicts and node not in chain:
            chain.append(node)
            node = next(iter(direct[node]))
        if node in chain:
            loop = chain[chain.index(node):]
            start = loop.index(min(loop))
            cycles.add(tuple(loop[start:] + loop[:start]))
        elif node not in conflicts:
            resolved[alias] = node
    return {'resolved': resolved, 'conflicts': conflicts, 'cycles': sorted(map(list, cycles))}


def path_collisions(paths):
    """Paths that become the same name on case-insensitive or NFC/NFD filesystems."""
    groups = defaultdict(set)
    for path in paths:
        groups[unicodedata.normalize('NFC', path).casefold()].add(path)
    return sorted(sorted(group) for group in groups.values() if len(group) > 1)
