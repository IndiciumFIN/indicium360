"""Enumerate grouped identifiers one by one. Enumeration is not assessment or closure."""
import json
import re
import subprocess
from collections import Counter
from pathlib import Path

PACKAGES = Path('docs/planning/efx-global-completion-candidate-v0.1.0.md')
LINKAGE = Path('registers/execution/r.e.activity-linkage.register.json')
MATRIX = Path('registers/execution/r.e.delivery-matrix.register.json')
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
    except (OSError, ValueError, ImportError, subprocess.CalledProcessError):
        return None


def _optional_json(root, path):
    """Read a derived register when present; absence degrades to diagnostics only."""
    try:
        return json.loads((Path(root) / path).read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return None


def requirement_execution(requirement_rows):
    """Per-requirement executable gate and per-layer progress. Diagnostic only.

    A requirement is EXECUTABLE_PASS when it has a unique binding candidate and
    at least one bound test and script; otherwise EXECUTABLE_HOLD with explicit
    gaps. Nothing here certifies, closes or writes back.
    """
    rows = []
    for row in requirement_rows:
        gaps = []
        if row['bind_status'] == 'UNBOUND':
            gaps.append('NO_BINDING')
        if row['test_gap']:
            gaps.append(row['test_gap'])
        if row['script_gap']:
            gaps.append(row['script_gap'])
        rows.append({'id': row['id'], 'structure': row['structure'], 'layer': row.get('layer'),
                     'status': 'EXECUTABLE_PASS' if not gaps else 'EXECUTABLE_HOLD',
                     'gaps': gaps, 'certified': False, 'formal_closure': False,
                     'creates_execution': False})
    def bucket(rows, key):
        counts = {}
        for row in rows:
            name = key(row)
            counts.setdefault(name, {'requirements': 0, 'executable_pass': 0, 'executable_hold': 0,
                                     'with_tests': 0, 'with_scripts': 0})
            counts[name]['requirements'] += 1
            counts[name]['executable_pass'] += row['status'] == 'EXECUTABLE_PASS'
            counts[name]['executable_hold'] += row['status'] == 'EXECUTABLE_HOLD'
        return dict(sorted(counts.items()))
    source = {row['id']: row for row in requirement_rows}
    gate = {row['id']: row for row in rows}
    def coverage(name):
        total = len(source.get(name, {}).get('tests') or [])
        return total
    by_structure = {}
    for name, count in bucket([r for r in rows if r['structure'] != 'PACKAGE'],
                              lambda r: r['id']).items():
        by_structure[name] = dict(count,
                                  test_coverage=coverage(name),
                                  script_coverage=len(source.get(name, {}).get('scripts') or []))
    packages_by_layer = {}
    for name, count in bucket([r for r in rows if r['structure'] == 'PACKAGE'],
                              lambda r: r.get('layer') or 'H00').items():
        members = [source[r['id']] for r in rows if r['structure'] == 'PACKAGE' and (r.get('layer') or 'H00') == name]
        packages_by_layer[name] = dict(count,
                                       with_tests=sum(bool(m['tests']) for m in members),
                                       with_scripts=sum(bool(m['scripts']) for m in members))
    totals = {'requirements': len(rows),
              'executable_pass': sum(r['status'] == 'EXECUTABLE_PASS' for r in rows),
              'executable_hold': sum(r['status'] == 'EXECUTABLE_HOLD' for r in rows),
              'unbound': sum(r['status'] == 'EXECUTABLE_UNBOUND' for r in rows)}
    return {'rows': rows, 'progress': {'by_structure': by_structure,
                                       'packages_by_layer': packages_by_layer,
                                       'totals': totals},
            'canonical_writeback': False, 'formal_closure': False}


def census(root, master, known, legacy_declared=None):
    root = Path(root)
    links = (master.get('identifier_reconciliation') or {}).get('links') or {}
    layers_index = {row['id']: row for row in links.get('layer', [])}
    text = (root / PACKAGES).read_text(encoding='utf-8')
    packages, unknown_owners, unknown_refs = [], [], []
    for package, owners in PACKAGE_ROW.findall(text):
        layer = layers_index.get(package[:3])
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
                                'individualization': 'INDIVIDUAL_MAPPING' if mapped in known and mapped else 'GROUP_INHERITED',
                                'certified': False, 'formal_closure': False, 'creates_execution': False})
    cases = _cases()
    verticals = []
    for row in links.get('vertical', []):
        gate = VERTICAL_GATES.get(row['id'])
        slots = None if not cases or not gate else cases['gates'][gate]['total']
        verticals.append({'id': row['id'], 'owner': row.get('owner'), 'execution_refs': list(row.get('execution_refs') or []),
                          'owner_in_declared_refs': row.get('owner') in (row.get('execution_refs') or []),
                          'requirement_slots': slots, 'requirements_assessed': False, 'certified': False,
                          'formal_closure': False, 'creates_execution': False})
        if row.get('owner') not in known:
            unknown_owners.append(row['id'])
        unknown_refs.extend(ref for ref in row.get('execution_refs') or [] if ref not in known)
    vertical_scope_mismatch = sorted(row['id'] for row in verticals if not row['owner_in_declared_refs'])
    legacy_named = members.get('LEGACY-001-046', 0)
    declared = legacy_named if legacy_declared is None else legacy_declared
    pilots = master.get('pilots') or []
    deliverables = [item for pilot in pilots for item in pilot.get('documentation') or []]
    assessed = sum(item.get('applicability') not in (None, 'NOT_ASSESSED') for item in deliverables)

    # Derived registers supply per-EXEC tests and per-identifier binding owners.
    # Absence degrades the diagnostics; the canonical enumeration stays identical.
    linkage = _optional_json(root, LINKAGE)
    matrix = _optional_json(root, MATRIX)
    tests_by_execution = {}
    if matrix:
        for execution in matrix.get('executions') or []:
            tests_by_execution[execution['id']] = sorted(execution.get('tests') or [])
    binding_owners = {}
    if linkage:
        for binding in linkage.get('bindings') or []:
            binding_owners.setdefault(binding.get('id'), set()).add(binding.get('owner'))
    code_by_execution = {}
    if matrix:
        for execution in matrix.get('executions') or []:
            code_by_execution[execution['id']] = sorted(execution.get('code') or [])
    linkage_activities = (linkage or {}).get('activities') or []
    linkage_subactivities = [item for item in (linkage or {}).get('bindings') or []
                             if item.get('kind') == 'EXEC_SUBACTIVITY']

    def tests_for(refs):
        return sorted({path for ref in refs for path in tests_by_execution.get(ref, [])})

    def declared_rows(kind):
        found = []
        for row in links.get(kind, []):
            refs = list(row.get('execution_refs') or [])
            if row.get('owner') not in known:
                unknown_owners.append(row['id'])
            unknown_refs.extend(ref for ref in refs if ref not in known)
            found.append({'id': row['id'], 'owner': row.get('owner'), 'execution_refs': refs,
                          'associated_executions': refs, 'association_basis': 'ENUMERATED_ASSOCIATION',
                          'tests': [],
                          'status': 'ENUMERATED_NOT_ASSESSED',
                          'certified': False, 'formal_closure': False, 'creates_execution': False})
        return found

    layers, modules = declared_rows('layer'), declared_rows('module')

    def requirement_row(kind, row):
        refs = list(row.get('execution_refs') or [])
        tests = tests_for(refs)
        candidates = sorted({owner for owner in binding_owners.get(row['id']) or set() if owner})
        scripts = sorted({path for ref in refs for path in code_by_execution.get(ref, [])} - set(tests))
        activities = sorted({item['id'] for item in linkage_activities if item.get('owner') in refs})
        subactivities = sorted({item['id'] for item in linkage_subactivities if item.get('owner') in refs})
        return {'id': row['id'], 'structure': kind, 'coordinator': row.get('owner'),
                'layer': row.get('layer'),
                'executors': [ref for ref in refs if ref != row.get('owner')],
                'binding_candidates': candidates,
                'bind_status': ('CANDIDATE' if len(candidates) == 1
                                else 'HOLD_MAPPING' if candidates else 'UNBOUND'),
                'tests': tests, 'test_gap': None if tests else 'NO_TEST_BOUND',
                'scripts': scripts, 'script_gap': None if scripts else 'NO_SCRIPT_BOUND',
                'activities': activities,
                'activity_gap': None if activities else 'NO_ACTIVITY_BOUND',
                'subactivities': subactivities,
                'certified': False, 'formal_closure': False, 'creates_execution': False}

    requirement_rows = ([requirement_row('LAYER', row) for row in layers]
                        + [requirement_row('MODULE', row) for row in modules]
                        + [requirement_row('VERTICAL', row) for row in verticals]
                        + [requirement_row('PACKAGE', row) for row in packages])
    assessment = {'requirements': len(requirement_rows),
                  'with_unique_binding': sum(row['bind_status'] == 'CANDIDATE' for row in requirement_rows),
                  'hold_mapping': sum(row['bind_status'] == 'HOLD_MAPPING' for row in requirement_rows),
                  'unbound': sum(row['bind_status'] == 'UNBOUND' for row in requirement_rows),
                  'requirements_with_tests': sum(bool(row['tests']) for row in requirement_rows),
                  'requirements_with_scripts': sum(bool(row['scripts']) for row in requirement_rows),
                  'requirements_with_activities': sum(bool(row['activities']) for row in requirement_rows),
                  'members_with_individual_binding': sum(row['individualization'] == 'INDIVIDUAL_MAPPING'
                                                         for row in member_rows),
                  'measurable': True, 'canonical_writeback': False}
    return {'packages': len(packages), 'package_rows': packages, 'duplicate_packages': duplicate_packages,
            'owner_scope_mismatch': [row['id'] for row in packages if not row['owner_in_declared_refs']],
            'members': members, 'member_rows': member_rows, 'verticals': verticals,
            'vertical_scope_mismatch': vertical_scope_mismatch,
            'unknown_package_owners': unknown_owners, 'unknown_execution_refs': sorted(set(unknown_refs)),
            'certified': 0, 'progress': None, 'formal_closure': False, 'canonical_writeback': False,
            'pilots': len(pilots),
            'pilots_without_contract': sum(not pilot.get('contract_ref') for pilot in pilots),
            'deliverable_slots': len(deliverables), 'deliverables_assessed': assessed,
            'legacy_named': legacy_named, 'legacy_declared': declared, 'legacy_gap': declared - legacy_named,
            'layers': layers, 'modules': modules,
            'requirement_rows': requirement_rows, 'assessment': assessment,
            'counts': {'packages': len(packages), 'pilots': len(pilots), 'deliverables': len(deliverables),
                       'members': len(member_rows), 'verticals': len(verticals),
                       'layers': len(layers), 'modules': len(modules),
                       'requirements': len(requirement_rows)}}
