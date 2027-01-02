"""Enumerate grouped identifiers one by one. Enumeration is not assessment or closure."""
import json
import re
import subprocess
from collections import Counter
from pathlib import Path

PACKAGES = Path('docs/planning/efx-global-completion-candidate-v0.1.0.md')
LINKAGE = Path('registers/execution/r.e.activity-linkage.register.json')
MATRIX = Path('registers/execution/r.e.delivery-matrix.register.json')
DEPENDENCIES = Path('registers/execution/r.e.requirement-dependencies.register.json')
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


def requirement_execution(requirement_rows, root=None):
    """Classify readiness without claiming test execution or functional proof.

    Requirements are READY_CANDIDATE only when their binding, activity,
    artifact/test references, and explicitly declared dependency graph are
    complete. Missing dependency declarations remain HOLD; execution evidence,
    certification, closure, and writeback are outside this diagnostic.
    """
    from pathlib import Path
    from tools.efx.graph import waves

    requirements = list(requirement_rows)
    root_path = Path(root).resolve() if root is not None else None
    source = {row['id']: row for row in requirements}
    if len(source) != len(requirements):
        raise ValueError('DUPLICATE_REQUIREMENT_ID')

    base_gaps = {}
    dependency_map = {}
    graph_rows = []
    dependency_unassessed = set()
    artifact_paths_verified = {}
    for row in requirements:
        rid = row['id']
        gaps = []
        if row.get('bind_status') != 'CANDIDATE':
            gaps.append('BINDING_NOT_RESOLVED')
        if row.get('activity_gap') or not row.get('activities'):
            gaps.append(row.get('activity_gap') or 'NO_ACTIVITY_BOUND')
        if row.get('test_gap') or not row.get('tests'):
            gaps.append(row.get('test_gap') or 'NO_TEST_BOUND')
        if row.get('script_gap') or not row.get('scripts'):
            gaps.append(row.get('script_gap') or 'NO_SCRIPT_BOUND')

        paths_verified = root_path is not None
        for field, label in (('tests', 'TEST'), ('scripts', 'SCRIPT')):
            for reference in row.get(field) or []:
                if root_path is None:
                    gaps.append('ARTIFACT_PATHS_UNASSESSED')
                    paths_verified = False
                    continue
                if not isinstance(reference, str) or not reference:
                    gaps.append('INVALID_' + label + '_ARTIFACT_PATH')
                    paths_verified = False
                    continue
                relative = Path(reference)
                if relative.is_absolute() or '..' in relative.parts:
                    gaps.append('INVALID_' + label + '_ARTIFACT_PATH:' + reference)
                    paths_verified = False
                    continue
                try:
                    path = (root_path / relative).resolve()
                    path.relative_to(root_path)
                except (OSError, RuntimeError, ValueError):
                    gaps.append('INVALID_' + label + '_ARTIFACT_PATH:' + reference)
                    paths_verified = False
                    continue
                if not path.is_file():
                    gaps.append(label + '_ARTIFACT_MISSING:' + reference)
                    paths_verified = False
        artifact_paths_verified[row['id']] = paths_verified

        dependencies = row.get('dependencies')
        if dependencies is None:
            gaps.append('DEPENDENCIES_UNASSESSED')
            dependency_unassessed.add(rid)
            dependencies = []
        elif (not isinstance(dependencies, list)
              or any(not isinstance(dep, str) or not dep for dep in dependencies)):
            gaps.append('INVALID_DEPENDENCIES')
            dependencies = []
        else:
            if len(set(dependencies)) != len(dependencies):
                gaps.append('DUPLICATE_DEPENDENCY')
            for dep in sorted(set(dependencies) - set(source)):
                gaps.append('UNRESOLVED_DEPENDENCY:' + dep)
            dependencies = [dep for dep in dependencies if dep in source]

        base_gaps[rid] = gaps
        dependency_map[rid] = dependencies
        graph_rows.append({'id': rid, 'dependencies': dependencies})

    try:
        wave_batches = waves(graph_rows)
        order = [rid for wave in wave_batches for rid in wave]
        wave_by_id = {rid: number for number, wave in enumerate(wave_batches, start=1)
                      for rid in wave}
    except ValueError as exc:
        if str(exc) != 'DEPENDENCY_CYCLE':
            raise
        for rid in source:
            base_gaps[rid].append('DEPENDENCY_CYCLE')
        order = sorted(source)
        wave_by_id = {}

    statuses = {}
    rows = []
    for rid in order:
        gaps = list(base_gaps[rid])
        for dep in dependency_map[rid]:
            if statuses.get(dep) != 'READY_CANDIDATE':
                gaps.append('DEPENDENCY_NOT_READY:' + dep)
        gaps = sorted(set(gaps))
        status = 'READY_CANDIDATE' if not gaps else 'HOLD'
        statuses[rid] = status
        dependency_gaps = [gap for gap in gaps if gap.startswith((
            'DEPENDENCIES_', 'INVALID_DEPENDENCIES', 'DUPLICATE_DEPENDENCY',
            'UNRESOLVED_DEPENDENCY:', 'DEPENDENCY_CYCLE', 'DEPENDENCY_NOT_READY:'))]
        dependency_status = ('UNASSESSED' if rid in dependency_unassessed else
                             'BLOCKED' if dependency_gaps else 'RESOLVED')
        source_row = source[rid]
        rows.append({'id': rid, 'structure': source_row['structure'],
                     'layer': source_row.get('layer'), 'status': status,
                     'dependency_wave': wave_by_id.get(rid),
                     'dependency_status': dependency_status,
                     'dependencies': list(source_row.get('dependencies') or []),
                     'gaps': gaps, 'artifact_paths_verified': artifact_paths_verified[rid],
                     'functional_execution_status': 'NOT_EXECUTED',
                     'evidence_commit': None, 'certified': False,
                     'formal_closure': False, 'creates_execution': False})

    def bucket(selected, key):
        counts = {}
        for row in selected:
            name = key(row)
            counts.setdefault(name, {'requirements': 0, 'ready_candidate': 0,
                                     'hold': 0, 'with_tests': 0, 'with_scripts': 0})
            counts[name]['requirements'] += 1
            counts[name]['ready_candidate'] += row['status'] == 'READY_CANDIDATE'
            counts[name]['hold'] += row['status'] == 'HOLD'
            counts[name]['with_tests'] += bool(source[row['id']].get('tests'))
            counts[name]['with_scripts'] += bool(source[row['id']].get('scripts'))
        return dict(sorted(counts.items()))

    by_structure = {}
    for name, count in bucket([row for row in rows if row['structure'] != 'PACKAGE'],
                              lambda row: row['id']).items():
        by_structure[name] = dict(count,
                                  test_coverage=len(source[name].get('tests') or []),
                                  script_coverage=len(source[name].get('scripts') or []))
    packages_by_layer = bucket([row for row in rows if row['structure'] == 'PACKAGE'],
                               lambda row: row.get('layer') or 'H00')
    totals = {'requirements': len(rows),
              'ready_candidate': sum(row['status'] == 'READY_CANDIDATE' for row in rows),
              'hold': sum(row['status'] == 'HOLD' for row in rows),
              'unbound': sum(source[row['id']].get('bind_status') == 'UNBOUND' for row in rows),
              'hold_mapping': sum(source[row['id']].get('bind_status') == 'HOLD_MAPPING' for row in rows),
              'with_tests': sum(bool(source[row['id']].get('tests')) for row in rows),
              'with_scripts': sum(bool(source[row['id']].get('scripts')) for row in rows),
              'with_activities': sum(bool(source[row['id']].get('activities')) for row in rows),
              'dependencies_unassessed': len(dependency_unassessed)}
    return {'rows': rows, 'progress': {'by_structure': by_structure,
                                        'packages_by_layer': packages_by_layer,
                                        'totals': totals},
            'canonical_writeback': False, 'formal_closure': False}


def requirement_gate_ready(execution, expected=87):
    """Return whether the expected population is ready, never executed/certified."""
    totals = execution.get('progress', {}).get('totals', {})
    rows = execution.get('rows') or []
    return (totals.get('requirements') == expected
            and totals.get('ready_candidate') == expected
            and totals.get('hold') == 0
            and totals.get('unbound') == 0
            and totals.get('hold_mapping') == 0
            and len(rows) == expected
            and all(row.get('status') == 'READY_CANDIDATE'
                    and row.get('functional_execution_status') == 'NOT_EXECUTED'
                    and not row.get('certified') and not row.get('formal_closure')
                    and not row.get('creates_execution') for row in rows)
            and execution.get('canonical_writeback') is False
            and execution.get('formal_closure') is False)


def declare_dependencies(requirement_rows, document):
    """Apply dependencies declared by a person. Undeclared requirements stay unassessed."""
    rows = {row['id']: row for row in requirement_rows}
    seen = set()
    for item in document['requirements']:
        rid, needs = item['id'], item['depends_on']
        if (rid in seen or rid not in rows or not isinstance(needs, list) or rid in needs
                or len(set(needs)) != len(needs) or set(needs) - rows.keys()):
            raise ValueError('INVALID_REQUIREMENT_DEPENDENCY:' + rid)
        seen.add(rid)
        rows[rid]['dependencies'] = list(needs)
    return requirement_rows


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
    declared_dependencies = _optional_json(root, DEPENDENCIES)
    if declared_dependencies:
        declare_dependencies(requirement_rows, declared_dependencies)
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
