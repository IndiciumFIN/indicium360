"""Enumerate grouped identifiers one by one. Enumeration is not assessment or closure."""
import re
import subprocess
from collections import Counter
from pathlib import Path

PACKAGES = Path('docs/planning/efx-global-completion-candidate-v0.1.0.md')
SAME_PREFIX = re.compile(r'^([A-Z]+)(\d+)-\1(\d+)$')
HYPHENATED = re.compile(r'^([A-Z]+)-(\d+)-(\d+)$')
PACKAGE_ROW = re.compile(r'^\| (H\d{2}\.\d{2}) \| [^|]+ \| ([^|]+) \|', re.M)
VERTICAL_GATES = {'E05': 'G2', 'E06': 'G3', 'E07': 'G4'}


def exact_bind(requirements, implementations):
    """Bind only an explicit unique reference. Ambiguity stays HOLD_MAPPING."""
    index = {}
    for row in implementations:
        for ref in set(row.get('requirement_refs') or []):
            index.setdefault(ref, []).append(row['id'])
    found = []
    for requirement in sorted(set(requirements)):
        candidates = sorted(set(index.get(requirement, [])))
        found.append({'id': requirement, 'candidates': candidates,
                      'status': 'CANDIDATE' if len(candidates) == 1 else 'HOLD_MAPPING',
                      'certified': False, 'formal_closure': False})
    return found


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


def _cases():
    try:
        from tools.execution.orchestrator import functional_case_inventory
        return functional_case_inventory()
    except (OSError, ValueError, subprocess.CalledProcessError):
        return None


def census(root, master, known, legacy_declared=None):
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
        packages.append({'id': package, 'layer': package[:3], 'owner': owner, 'execution_refs': refs,
                         'owner_in_declared_refs': owner in refs, 'status': 'CANDIDATE', 'certified': False,
                         'formal_closure': False, 'individualization': 'ENUMERATED_NOT_ASSESSED',
                         'creates_execution': False})
    duplicate_packages = sorted(identifier for identifier, count in Counter(row['id'] for row in packages).items() if count > 1)
    member_rows, members = [], {}
    for row in links.get('group', []):
        names = expand(row['id'])
        members[row['id']] = len(names)
        if row.get('owner') not in known:
            unknown_owners.append(row['id'])
        unknown_refs.extend(ref for ref in row.get('execution_refs') or [] if ref not in known)
        for name in names:
            number = re.search(r'(\d+)$', name)
            mapped = _execution(number.group(1)) if row['id'].startswith('LEGACY-') and number else None
            member_rows.append({'id': name, 'group': row['id'], 'owner': row.get('owner'),
                                'execution_refs': [mapped] if mapped else list(row.get('execution_refs') or []),
                                'mapped_execution': mapped if mapped in known else None,
                                'certified': False, 'formal_closure': False, 'creates_execution': False})
    cases = _cases()
    verticals = []
    for row in links.get('vertical', []):
        gate = VERTICAL_GATES.get(row['id'])
        slots = None if not cases or not gate else cases['gates'][gate]['total']
        verticals.append({'id': row['id'], 'owner': row.get('owner'), 'execution_refs': list(row.get('execution_refs') or []),
                          'requirement_slots': slots, 'requirements_assessed': False, 'certified': False,
                          'formal_closure': False, 'creates_execution': False})
        if row.get('owner') not in known:
            unknown_owners.append(row['id'])
    legacy_named = members.get('LEGACY-001-046', 0)
    declared = legacy_named if legacy_declared is None else legacy_declared
    pilots = master.get('pilots') or []
    deliverables = [item for pilot in pilots for item in pilot.get('documentation') or []]
    assessed = sum(item.get('applicability') not in (None, 'NOT_ASSESSED') for item in deliverables)

    def declared_rows(kind):
        found = []
        for row in links.get(kind, []):
            refs = list(row.get('execution_refs') or [])
            if row.get('owner') not in known:
                unknown_owners.append(row['id'])
            unknown_refs.extend(ref for ref in refs if ref not in known)
            found.append({'id': row['id'], 'owner': row.get('owner'), 'execution_refs': refs,
                          'dependencies': refs, 'tests': [], 'status': 'ENUMERATED_NOT_ASSESSED',
                          'certified': False, 'formal_closure': False, 'creates_execution': False})
        return found

    layers, modules = declared_rows('layer'), declared_rows('module')
    return {'packages': len(packages), 'package_rows': packages, 'duplicate_packages': duplicate_packages,
            'owner_scope_mismatch': [row['id'] for row in packages if not row['owner_in_declared_refs']],
            'members': members, 'member_rows': member_rows, 'verticals': verticals,
            'unknown_package_owners': unknown_owners, 'unknown_execution_refs': sorted(set(unknown_refs)),
            'certified': 0, 'progress': None, 'formal_closure': False, 'canonical_writeback': False,
            'pilots': len(pilots),
            'pilots_without_contract': sum(not pilot.get('contract_ref') for pilot in pilots),
            'deliverable_slots': len(deliverables), 'deliverables_assessed': assessed,
            'legacy_named': legacy_named, 'legacy_declared': declared, 'legacy_gap': declared - legacy_named,
            'layers': layers, 'modules': modules,
            'counts': {'packages': len(packages), 'pilots': len(pilots), 'deliverables': len(deliverables),
                       'members': len(member_rows), 'verticals': len(verticals),
                       'layers': len(layers), 'modules': len(modules)}}
