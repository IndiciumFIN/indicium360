"""Diagnostics for the capability tokens that had no control. Nothing here certifies or writes registers."""
import ast
import hashlib
import json
import re
import subprocess
from pathlib import Path


def _hold(identifier, **extra):
    return {'id': identifier, 'certified': False, 'formal_closure': False,
            'canonical_writeback': False, **extra}


def orphan_files(modules, imported, entrypoints):
    orphans = sorted(path for path in modules if path not in imported and path not in entrypoints)
    return _hold('AUT-A07', status='CANDIDATE_ORPHAN', paths=orphans, count=len(orphans))


def obsolete_artifact(recorded, current):
    if not current:
        return _hold('AUT-A08', status='CURRENT_TREE_ABSENT', paths=[], absent=[], count=None)
    replaced = sorted(path for path, blob in recorded.items() if path in current and current[path] != blob)
    absent = sorted(path for path in recorded if path not in current)
    return _hold('AUT-A08', status='COMPARED', paths=replaced, absent=absent, count=len(replaced))


def semantic_activity_dedup(items):
    groups = {}
    for item in items:
        key = ' '.join(str(item.get('activity', '')).casefold().split())
        groups.setdefault(key, []).append(item.get('id'))
    duplicates = [{'activity': key, 'ids': ids} for key, ids in sorted(groups.items()) if key and len(ids) > 1]
    return _hold('AUT-C05', status='DUPLICATE' if duplicates else 'NO_EXACT_DUPLICATE', duplicates=duplicates)


def new_activity_policy(existing, proposed):
    key = ' '.join(proposed.casefold().split())
    known = {' '.join(str(item).casefold().split()) for item in existing}
    decision = 'DUPLICATE_NOT_CREATED' if key in known else 'OWN_EXEC_REQUIRED_NOT_CREATED'
    return _hold('AUT-C06', decision=decision, created=False)


def weighted_progress(items):
    for item in items:
        weight = item.get('weight')
        if isinstance(weight, bool) or not isinstance(weight, (int, float)):
            return _hold('AUT-C10', status='WEIGHTS_ABSENT', progress=None)
    total = sum(item['weight'] for item in items)
    if total <= 0:
        return _hold('AUT-C10', status='WEIGHTS_INVALID', progress=None)
    done = sum(item['weight'] for item in items if item.get('status') == 'MERGED')
    return _hold('AUT-C10', status='COMPUTED', progress=done / total)


def deterministic_reference_repair(broken, known):
    proposals = []
    for ref in broken:
        matches = [path for path in known if path == ref or path.endswith('/' + ref)]
        proposals.append({'ref': ref, 'replacement': matches[0] if len(matches) == 1 else None,
                          'reason': None if len(matches) == 1 else 'AMBIGUOUS_OR_UNKNOWN'})
    return _hold('AUT-D04', proposals=proposals, apply_authorized=False)


def _pilot_links(identifier, pilots, links):
    rows = [{'pilot_id': pilot, 'links': list(links.get(pilot, [])), 'linked': bool(links.get(pilot))} for pilot in pilots]
    return _hold(identifier, rows=rows, linked=sum(row['linked'] for row in rows), total=len(rows))


def pilot_artifact_link(pilots, links):
    return _pilot_links('AUT-E02', pilots, links)


def pilot_test_link(pilots, links):
    return _pilot_links('AUT-E05', pilots, links)


def pilot_validator_link(pilots, links):
    return _pilot_links('AUT-E06', pilots, links)


def pilot_functional_certification(pilot_id):
    if isinstance(pilot_id, (list, tuple)):
        return _hold('AUT-E08', pilot_ids=len(pilot_id), status='HOLD')
    return _hold('AUT-E08', pilot_id=pilot_id, status='HOLD')


def implementation_without_requirement(implementations, required):
    missing = sorted(set(implementations) - set(required))
    return _hold('AUT-E10', paths=missing, count=len(missing))


def coverage_drop(previous, current):
    if previous is None or current is None:
        status = 'INSUFFICIENT_HISTORY'
    elif current < previous:
        status = 'DROP'
    else:
        status = 'NO_DROP'
    return _hold('AUT-F03', status=status, previous=previous, current=current)


def disabled_tests(sources):
    hits = [path for path, text in sources if 'unittest.skip' in text or 'pytest.mark.skip' in text]
    return _hold('AUT-F04', paths=sorted(hits), count=len(hits))


def end_to_end_suite(paths):
    found = sorted(path for path in paths if 'e2e' in path or 'end_to_end' in path)
    return _hold('AUT-F06', status='FOUND' if found else 'NOT_FOUND', paths=found)


def module_integration_suite(paths):
    found = sorted(path for path in paths if 'integration' in path)
    return _hold('AUT-F07', status='FOUND' if found else 'NOT_FOUND', paths=found)


def implanted_functionality_certified():
    return _hold('AUT-F10', status='HOLD')


def rollback_plan(backup):
    digest = backup.get('sha256') if isinstance(backup, dict) else None
    branches = backup.get('branches') if isinstance(backup, dict) else None
    if not isinstance(digest, str) or re.fullmatch(r'[0-9a-f]{64}', digest) is None or not branches:
        return _hold('AUT-G09', status='BACKUP_ABSENT', executed=False, bytes_verified=False)
    path = backup.get('path')
    if not path:
        return _hold('AUT-G09', status='HASH_FORMAT_ONLY', executed=False, bytes_verified=False)
    try:
        actual = hashlib.sha256(Path(path).read_bytes()).hexdigest()
    except OSError:
        return _hold('AUT-G09', status='BACKUP_UNREADABLE', executed=False, bytes_verified=False)
    if actual != digest:
        return _hold('AUT-G09', status='BACKUP_HASH_MISMATCH', executed=False, bytes_verified=False)
    return _hold('AUT-G09', status='RESTORABLE_NOT_EXECUTED', executed=False, bytes_verified=True)


def post_update_audit(before, after):
    changed = sorted(key for key in set(before) | set(after) if before.get(key) != after.get(key))
    return _hold('AUT-G10', changed=changed)


def module_certification(modules):
    return _hold('AUT-H08', modules=[{'id': module, 'certified': False} for module in modules])


def global_platform_certification():
    return _hold('AUT-H09', status='BLOCKED')


def completeness_indicator(counts):
    total = sum(counts.values())
    present = counts.get('IMPLEMENTATION_TOKEN', 0)
    return _hold('AUT-I06', scope='CONTROL_TOKEN_COVERAGE_NOT_PLATFORM',
                 token_coverage=None if not total else present / total)


def exec_stagnation(observations):
    by_id = {}
    for row in observations:
        by_id.setdefault(row['id'], []).append(row['status'])
    if not by_id or any(len(statuses) < 2 for statuses in by_id.values()):
        return _hold('AUT-I09', status='INSUFFICIENT_HISTORY', stagnant=[])
    stagnant = sorted(identifier for identifier, statuses in by_id.items() if len(set(statuses)) == 1)
    return _hold('AUT-I09', status='OBSERVED', stagnant=stagnant)


def _imported_modules(text):
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return []
    found = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            found.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            found.append(node.module)
    return found


def _head_blobs(root):
    try:
        raw = subprocess.check_output(['git', '-C', str(root), 'ls-tree', '-r', '-z', 'HEAD'], timeout=60)
    except (OSError, subprocess.CalledProcessError):
        return {}
    tree = {}
    for record in raw.split(b'\0'):
        if not record:
            continue
        meta, path = record.split(b'\t', 1)
        _mode, kind, oid = meta.decode('ascii').split()
        if kind == 'blob':
            tree[path.decode('utf-8', 'surrogateescape')] = oid
    return tree


def _previous_test_count(root):
    try:
        text = subprocess.check_output(['git', '-C', str(root), 'grep', '-h', 'def test_', 'HEAD^', '--', '*.py'], text=True, stderr=subprocess.DEVNULL)
    except (OSError, subprocess.CalledProcessError):
        return None
    return len(re.findall(r'(?m)^[ \t]*def test_', text))


def _previous_statuses(root, identifiers):
    try:
        raw = subprocess.check_output(['git', '-C', str(root), 'show', 'HEAD^:registers/execution/r.e.execution-ledger.register.json'], stderr=subprocess.DEVNULL)
    except (OSError, subprocess.CalledProcessError):
        return []
    try:
        ledger = json.loads(raw)
    except ValueError:
        return []
    plans = [entry['completion_plan'] for entry in ledger.get('entries', []) if entry.get('completion_plan', {}).get('items')]
    if not plans:
        return []
    return [{'id': item.get('id'), 'status': item.get('status')} for item in plans[-1]['items'] if item.get('id') in identifiers]


def run_remaining(root, ledger, counts=None, backup=None):
    root = Path(root)
    plans = [entry['completion_plan'] for entry in ledger.get('entries', [])
             if entry.get('completion_plan', {}).get('items')]
    items = plans[-1]['items'] if plans else []
    modules = []
    sources = []
    imported = set()
    entrypoints = set()
    unresolved = []
    for path in sorted([*root.glob('tools/**/*.py'), *root.glob('tests/**/*.py')]):
        relative = path.relative_to(root).as_posix()
        text = path.read_text(encoding='utf-8', errors='replace')
        modules.append(relative)
        sources.append((relative, text))
        if path.name == '__main__.py' or path.name.startswith('test_'):
            entrypoints.add(relative)
        for module in _imported_modules(text):
            if module.split('.')[0] not in ('tools', 'validators', 'tests'):
                continue
            candidate = module.replace('.', '/') + '.py'
            package = module.replace('.', '/') + '/__init__.py'
            if (root / candidate).is_file():
                imported.add(candidate)
            elif (root / package).is_file():
                imported.add(package)
            else:
                unresolved.append(candidate)
    unresolved = sorted(set(unresolved))
    workflow_dir = root / '.github' / 'workflows'
    if workflow_dir.is_dir():
        for workflow in workflow_dir.glob('*.yml'):
            text = workflow.read_text(encoding='utf-8', errors='replace')
            for relative in modules:
                if relative in text:
                    entrypoints.add(relative)
    work = root / 'registers' / 'work-status' / 'r.w.artifact-work-status.register.json'
    recorded, artifact_links = {}, {}
    pilots, test_links, validator_links = [], {}, {}
    plan_path = root / 'planning' / 'p.m.master-plan.plan.json'
    module_ids = []
    if plan_path.is_file():
        master = json.loads(plan_path.read_text(encoding='utf-8'))
        for pilot in master.get('pilots', []):
            pilots.append(pilot.get('id'))
            if pilot.get('tests_ref'):
                test_links[pilot['id']] = [pilot['tests_ref']]
            if pilot.get('validator_ref'):
                validator_links[pilot['id']] = [pilot['validator_ref']]
        module_ids = [row.get('id') for row in ((master.get('identifier_reconciliation') or {}).get('links') or {}).get('module') or []]
    if work.is_file():
        document = json.loads(work.read_text(encoding='utf-8'))
        for row in document.get('artifacts', []):
            if row.get('path') and row.get('blob_sha'):
                recorded.setdefault(row['path'], row['blob_sha'])
            if row.get('pilot_ref') and row.get('path'):
                artifact_links.setdefault(row['pilot_ref'], []).append(row['path'])
    current_blobs = _head_blobs(root)
    current_tests = sum(len(re.findall(r'(?m)^[ \t]*def test_', text)) for _path, text in sources)
    previous_tests = _previous_test_count(root)
    observations = [{'id': item.get('id'), 'status': item.get('status')} for item in items]
    observations += _previous_statuses(root, {row['id'] for row in observations})
    reports = [
        orphan_files(modules, imported, entrypoints),
        obsolete_artifact(recorded, current_blobs),
        semantic_activity_dedup([{'id': item.get('id'), 'activity': item.get('activity', '')} for item in items]),
        new_activity_policy([item.get('activity', '') for item in items], 'capacidade ainda nao registrada'),
        weighted_progress(items),
        deterministic_reference_repair(unresolved, modules),
        pilot_artifact_link(pilots, artifact_links),
        pilot_test_link(pilots, test_links),
        pilot_validator_link(pilots, validator_links),
        pilot_functional_certification(pilots),
        implementation_without_requirement(modules, sorted(entrypoints)),
        coverage_drop(previous_tests, current_tests),
        disabled_tests(sources),
        end_to_end_suite([path for path, _ in sources]),
        module_integration_suite([path for path, _ in sources]),
        implanted_functionality_certified(),
        rollback_plan(backup),
        post_update_audit(recorded, {path: current_blobs.get(path) for path in recorded}),
        module_certification(module_ids),
        global_platform_certification(),
        completeness_indicator(counts or {}),
        exec_stagnation(observations),
    ]
    if any(row.get('certified') or row.get('formal_closure') or row.get('canonical_writeback') for row in reports):
        raise ValueError('REMAINING_AUTOMATION_OVERREACH')
    return {'reports': reports, 'count': len(reports), 'certified': False,
            'formal_closure': False, 'canonical_writeback': False}
