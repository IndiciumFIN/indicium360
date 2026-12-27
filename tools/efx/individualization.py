"""Enumerate grouped identifiers one by one. Enumeration is not assessment or closure."""
import re
from pathlib import Path

PACKAGES = Path('docs/planning/efx-global-completion-candidate-v0.1.0.md')
SAME_PREFIX = re.compile(r'^([A-Z]+)(\d+)-\1(\d+)$')
HYPHENATED = re.compile(r'^([A-Z]+)-(\d+)-(\d+)$')
PACKAGE_ROW = re.compile(r'^\| (H\d{2}\.\d{2}) \| [^|]+ \| ([^|]+) \|', re.M)


def expand(identifier):
    matched = SAME_PREFIX.fullmatch(identifier)
    hyphen = identifier.startswith('LEGACY-')
    if hyphen:
        matched = HYPHENATED.fullmatch(identifier)
    if not matched:
        return [identifier]
    prefix, start, end = matched.group(1), int(matched.group(2)), int(matched.group(3))
    width = len(matched.group(2))
    separator = '-' if hyphen else ''
    return [f'{prefix}{separator}{number:0{width}d}' for number in range(start, end + 1)]


def _execution(token):
    return 'EXEC-%06d' % int(token)


def census(root, master, known):
    root = Path(root)
    links = (master.get('identifier_reconciliation') or {}).get('links') or {}
    layers = {row['id']: row for row in links.get('layer', [])}
    text = (root / PACKAGES).read_text(encoding='utf-8')
    packages, unknown_owners, unknown_refs = [], [], []
    for package, owners in PACKAGE_ROW.findall(text):
        layer = layers.get(package[:3])
        refs = [_execution(token) for token in re.findall(r'\d+', owners)]
        owner = None if layer is None else layer.get('owner')
        if owner not in known:
            unknown_owners.append(package)
        unknown_refs.extend(ref for ref in refs if ref not in known)
        packages.append({'id': package, 'owner': owner, 'execution_refs': refs,
                         'status': 'CANDIDATE', 'certified': False, 'formal_closure': False,
                         'individualization': 'ENUMERATED_NOT_ASSESSED', 'creates_execution': False})
    members = {}
    for row in links.get('group', []):
        names = expand(row['id'])
        members[row['id']] = len(names)
        if row.get('owner') not in known:
            unknown_owners.append(row['id'])
        unknown_refs.extend(ref for ref in row.get('execution_refs') or [] if ref not in known)
    pilots = master.get('pilots') or []
    deliverables = [item for pilot in pilots for item in pilot.get('documentation') or []]
    assessed = sum(item.get('applicability') not in (None, 'NOT_ASSESSED') for item in deliverables)
    return {'packages': len(packages), 'package_rows': packages, 'members': members,
            'unknown_package_owners': unknown_owners, 'unknown_execution_refs': sorted(set(unknown_refs)),
            'certified': 0, 'progress': None, 'formal_closure': False, 'canonical_writeback': False,
            'pilots': len(pilots),
            'pilots_without_contract': sum(not pilot.get('contract_ref') for pilot in pilots),
            'deliverable_slots': len(deliverables), 'deliverables_assessed': assessed,
            'counts': {'packages': len(packages), 'pilots': len(pilots), 'deliverables': len(deliverables),
                       'members': sum(members.values())}}
