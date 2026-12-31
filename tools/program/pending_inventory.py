"""Unified, read-only inventory for the existing program automation-gap report.

References identify source records, not new EXEC IDs. A census is not certification.
No writes to canonical registers, no branch changes, no external source retrieval.
"""
import hashlib
import json
import re
import subprocess
from collections import Counter
from pathlib import Path

LEDGER = 'registers/execution/r.e.execution-ledger.register.json'
MASTER = 'planning/p.m.master-plan.plan.json'
ACTIVITIES = 'registers/activity-registry.v0.4.0.json'
PILOTS = 'registers/pilot-registry.v0.2.0.json'
NORMS = 'registers/normative-matrix.v0.2.0.json'
WORK = 'registers/work-status/r.w.artifact-work-status.register.json'
RECONCILIATION = 'registers/r.r.register-reconciliation.register.json'
HANDOFF = 'docs/handoff/efx-handoff-integral-v1.0.0.md'
PLAN = 'docs/planning/efx-global-completion-candidate-v0.1.0.md'
OPEN = {'PARCIAL', 'PLANEJADO', 'PENDENTE', 'EM_EXECUCAO'}


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def keyed(rows, key, label):
    result = {}
    for row in rows:
        value = row[key]
        if not value or value in result:
            raise ValueError('DUPLICATE_OR_EMPTY_SOURCE_KEY:' + label)
        result[value] = row
    return result


def read_snapshot(root, sha, paths):
    """Read the exact operational commit, not worktree or a movable branch."""
    if not re.fullmatch(r'[0-9a-f]{40}', sha):
        raise ValueError('UNPINNED_CENSUS')
    result, sources = {}, {}
    for logical, path in paths.items():
        raw = subprocess.check_output(['git', '-C', str(root), 'show', sha + ':' + path],
                                      timeout=30)
        sources[logical] = {'path': path, 'sha256': digest(raw), 'bytes': len(raw), 'commit': sha}
        result[logical] = json.loads(raw) if path.endswith('.json') else raw.decode('utf-8')
    return result, sources


def verified_report_file(folder, report, name):
    raw = (Path(folder) / name).read_bytes()
    if digest(raw) != report['files'].get(name):
        raise ValueError('UNVERIFIED_M02_REPORT:' + name)
    return json.loads(raw)


def enumerate_pending(data, direct, planned, branch_report, disposition, proof, controls,
                      relationships, sources, sha, absorption, operational=None):
    """Build one deterministic matrix from existing source populations and controls."""
    ledger, master, legacy = data[LEDGER], data[MASTER], data[ACTIVITIES]
    work, norms, pilot_register = data[WORK], data[NORMS], data[PILOTS]
    records, keys, findings = [], set(), []
    known = set(direct) | set(planned)
    if any(not re.fullmatch(r'EXEC-[0-9]{6}', x) or x == 'EXEC-000000' for x in known):
        raise ValueError('INVALID_CANONICAL_EXEC')
    if direct != keyed(ledger['entries'], 'id', LEDGER):
        raise ValueError('DIRECT_SCOPE_MISMATCH')
    plans = [e['completion_plan'] for e in ledger['entries'] if e.get('completion_plan', {}).get('items')]
    if not plans or planned != keyed(plans[-1]['items'], 'id', LEDGER):
        raise ValueError('PLAN_SCOPE_MISMATCH')

    def add(kind, source, ref, status, detail, candidates=(), holds=(), **extra):
        ref = list(ref)
        key = (kind, source, json.dumps(ref, ensure_ascii=True, sort_keys=True))
        if key in keys:
            raise ValueError('DUPLICATE_SOURCE_RECORD:' + repr(key))
        keys.add(key)
        candidates = sorted(set(candidates))
        unresolved = sorted(set(candidates) - known)
        if unresolved:
            holds = [*holds, 'UNKNOWN_EXEC_REFERENCE']
            findings.append({'source': source, 'reference': ref, 'unknown_execs': unresolved})
        records.append({'kind': kind, 'source': source, 'origin_ref': ref,
                        'recorded_status': status, 'detail': detail,
                        'candidate_exec_refs': sorted(set(candidates) & known),
                        'holds': sorted(set(holds)), 'formal_closure_inferred': False, **extra})

    def ids(*numbers):
        return ['EXEC-%06d' % n for n in numbers]

    # Existing ledger selector, preserving overlapping direct entries and the active plan.
    # Active plan wins only where it has its own formal check; historical evidence remains visible.
    absorbed = {old: successor for successor, originals in absorption.items() for old in originals}
    criteria_count = Counter()
    for eid in sorted(known):
        history, current = direct.get(eid, {}), planned.get(eid, {})
        original_check, current_check = history.get('formal_closure_check'), current.get('formal_closure_check')
        closure = current_check or original_check or {}
        n = int(eid[5:])
        category = ('ACTIVE_OPEN' if current.get('status') in OPEN else
                    'INCORPORATED' if current.get('status') == 'MERGED' else
                    'HISTORICAL' if eid not in planned else 'ACTIVE_OTHER')
        candidate = ids(absorbed[n]) if n in absorbed else [eid]
        hold = []
        if closure.get('status') != 'APROVADO':
            hold.append('FORMAL_CLOSURE_UNVERIFIED')
        if original_check and current_check and original_check != current_check:
            hold.append('OVERLAPPING_CLOSURE_DIFF')
        if not closure:
            hold.append('MISSING_FORMAL_CHECK')
        add('EXEC', LEDGER, [eid], current.get('status', history.get('status')),
            current.get('activity', history.get('activity')), candidate, hold,
            population=category, direct_status=history.get('status'), plan_status=current.get('status'),
            closure_status=closure.get('status'), dependencies=current.get('dependencies', history.get('dependencies', [])),
            direct_closure=original_check if original_check and current_check and original_check != current_check else None)
        criteria = keyed(closure.get('criteria', []), 'id', eid)
        expected = {'CHK-%02d' % i for i in range(1, 14)}
        missing = sorted(expected - set(criteria))
        if missing:
            findings.append({'source': LEDGER, 'reference': [eid], 'missing_criteria': missing})
        for cid, row in sorted(criteria.items()):
            state = row.get('status', 'UNKNOWN')
            criteria_count[state] += 1
            holds = [] if state in {'APROVADO', 'NAO_APLICAVEL'} and row.get('evidence') else ['CRITERION_NOT_EVIDENCED']
            if cid == 'CHK-13' and row.get('description', '').startswith('Reconciliar e validar critérios e pendências herdados'):
                holds.append('GENERIC_ACCEPTANCE_REQUIRES_REVIEW')
            add('EXEC_CRITERION', LEDGER, [eid, cid], state, row.get('description'), [eid], holds,
                evidence=row.get('evidence', []))
    # Master Plan and activity registry share 48 source IDs; emit once with both references.
    fronts = keyed(master['activities'], 'id', MASTER)
    activities = keyed(legacy['activities'], 'id', ACTIVITIES)
    for ref in sorted(set(fronts) | set(activities)):
        f, a = fronts.get(ref, {}), activities.get(ref, {})
        c = [x.get('id') for x in a.get('closure_criteria', []) if x.get('status') != 'APROVADO']
        add('LEGACY_ACTIVITY', ACTIVITIES if a else MASTER, [ref], a.get('status', f.get('status')),
            a.get('title', f.get('subject')), (), ['EXEC_MAPPING_REVIEW'] +
            (['APPROVAL_OR_CRITERIA_UNVERIFIED'] if a.get('approval') != 'APPROVED' or c else []),
            master_reference=ref if f else None, master_acceptance=f.get('acceptance'),
            master_status=f.get('status'), approval=a.get('approval'), artifact_refs=a.get('artifact_refs', []),
            dependency_refs=a.get('closure_dependencies', []))
        for cid, row in sorted(keyed(a.get('closure_criteria', []), 'id', ref).items()):
            add('LEGACY_CRITERION', ACTIVITIES, [ref, cid], row.get('status'), row.get('description'),
                (), ['EXEC_MAPPING_REVIEW'], evidence=row.get('evidence_refs', []))
    for i, detail in enumerate(master['pending']):
        add('MASTER_PENDING', MASTER, ['pending', i], 'PENDING', detail, (), ['EXEC_MAPPING_REVIEW'])
    for key, value in sorted(master['policies'].items()):
        add('POLICY', MASTER, ['policies', key], 'REVIEW', value, (), ['POLICY_CONTROL_EVIDENCE_REVIEW'])

    # Existing validator supplies the unlinked/unknown pilot population.
    master_pilots = keyed(master['pilots'], 'id', MASTER)
    register_pilots = keyed(pilot_register['pilots'], 'id', PILOTS)
    normative_pilots = keyed(norms['pilots'], 'pilot_id', NORMS)
    if set(master_pilots) != set(register_pilots) or set(master_pilots) != set(normative_pilots):
        findings.append({'source': MASTER, 'pilot_register_delta': sorted(set(master_pilots) ^ set(register_pilots)),
                         'normative_delta': sorted(set(master_pilots) ^ set(normative_pilots))})
    if relationships['pilot_count'] != len(master_pilots):
        raise ValueError('PILOT_DIAGNOSTIC_SCOPE_MISMATCH')
    unlinked = set(relationships['unlinked_pilots'])
    for pid in sorted(set(master_pilots) | set(register_pilots) | set(normative_pilots)):
        p, r, n = master_pilots.get(pid, {}), register_pilots.get(pid, {}), normative_pilots.get(pid, {})
        missing = [field for field in ('contract_ref', 'validator_ref', 'tests_ref') if not p.get(field)]
        add('PILOT', MASTER, [pid], p.get('status', r.get('status')), p.get('type', r.get('type')),
            ids(65, 71, 93), (['NO_ARTIFACT_LINK'] if pid in unlinked else []) +
            ['MISSING_' + field.upper() for field in missing] + ['APPLICABILITY_AND_APPROVAL_REVIEW'],
            register_status=r.get('status'), approval=p.get('approval'), normative_applicability=n.get('applicability'))
        for did, row in sorted(keyed(p.get('documentation', []), 'id', pid).items()):
            add('PILOT_DELIVERABLE', MASTER, [pid, did], row.get('status'), row.get('kind'),
                ids(65, 74), ['APPLICABILITY_UNASSESSED'] if row.get('applicability') == 'NOT_ASSESSED' else ['DELIVERABLE_EVIDENCE_REVIEW'],
                applicability=row.get('applicability'), artifact_ref=row.get('artifact_ref'))
        add('PILOT_NORMATIVE', NORMS, [pid], n.get('applicability'), n.get('candidate_source_refs', []),
            ids(84, 85, 86), ['NORMATIVE_REQUIREMENTS_REVIEW'] +
            (['NO_REQUIREMENTS_RECORDED'] if not n.get('requirements') else []),
            requirements=n.get('requirements', []), approval=n.get('approval'))
        for index, requirement in enumerate(n.get('requirements', [])):
            add('NORMATIVE_REQUIREMENT', NORMS, [pid, index], 'SOURCE_RECORD', requirement,
                ids(84, 86, 87), ['REQUIREMENT_TRACEABILITY_REVIEW'])
    for sid, row in sorted(keyed(norms['source_catalog'], 'id', NORMS).items()):
        add('NORMATIVE_SOURCE', NORMS, [sid], row.get('source_status'), row.get('title'), ids(85, 86),
            ['SOURCE_EDITION_CLAUSE_AND_LICENSE_REVIEW'], edition_status=row.get('edition_status'), clause_status=row.get('clause_status'))
    if relationships['unknown_pilot_refs']:
        findings.append({'source': WORK, 'unknown_pilot_refs': relationships['unknown_pilot_refs']})

    artifacts = keyed(work['artifacts'], 'path', WORK)
    for path, row in sorted(artifacts.items()):
        extras = sorted(set(row.get('stages', {})) - set(work['stages']))
        if extras:
            findings.append({'source': WORK, 'reference': [path], 'undeclared_stages': extras})
        for stage in work['stages']:
            status = row.get('stages', {}).get(stage, 'MISSING')
            add('ARTIFACT_STAGE', WORK, [path, row.get('blob_sha'), stage], status, row.get('next_action'),
                ids(90, 91), [] if status == 'DONE' else ['STAGE_REVIEW'],
                baseline_commit=work.get('source_commit'), pilot_ref=row.get('pilot_ref'),
                stage_fingerprint=row.get('stage_fingerprints', {}).get(stage))
    for path, row in sorted(keyed(data[RECONCILIATION]['entries'], 'path', RECONCILIATION).items()):
        add('REGISTER_RECONCILIATION', RECONCILIATION, [path], row.get('status'), row.get('reason'),
            ids(73, 91), ['RECONCILIATION_REVIEW'], blob_sha=row.get('blob_sha'))

    # Reuse M02 independently proved disposition. Never fold branch occurrences into EXEC counts.
    branches = branch_report['branches']
    if branches.get('ChuchuBeleza') != (operational or sha) or proof.get('rows') != len(disposition):
        raise ValueError('M02_CENSUS_IDENTITY_MISMATCH')
    if not proof.get('complete') or proof.get('occurrences') != len(disposition):
        findings.append({'source': 'm02/g08-proof.json', 'proof_complete': False})
    for branch, commit in sorted(branches.items()):
        add('BRANCH', 'm02/report.json', [branch], 'CENSUSED', commit, ids(69, 89),
            ['BRANCH_DISPOSITION_REVIEW'])
    for row in sorted(disposition, key=lambda r: (r['branch'], r['path'], r['blob_sha'])):
        if branches.get(row['branch']) != row['commit']:
            raise ValueError('M02_OCCURRENCE_COMMIT_MISMATCH')
        add('BRANCH_ARTIFACT_OCCURRENCE', 'm02/g04-disposition.json',
            [row['branch'], row['path'], row['blob_sha']], row.get('classification'), row.get('reason'),
            ids(69, 70, 72), ['SEMANTIC_DISPOSITION_REVIEW'], source_commit=row['commit'],
            destination=row.get('destination'), ownership=row.get('ownership'))
    for row in sorted(controls['controls'], key=lambda r: r['path']):
        add('CONTROL_FILE', 'program/automation-inventory.json', [row['path']], row.get('syntax', 'DISCOVERED'),
            row['kind'], ids(94), ['CONTROL_COVERAGE_REVIEW'], sha256=row['sha256'])

    # Read source references already documented by the project; never allocate a new identifier.
    for path, text in ((HANDOFF, data[HANDOFF]), (PLAN, data[PLAN])):
        for number, line in enumerate(text.splitlines(), 1):
            if line.startswith('| AUT-') and path == HANDOFF:
                cells = [v.strip() for v in line.strip('|').split('|')]
                if len(cells) != 5:
                    raise ValueError('MALFORMED_AUT_SOURCE')
                key, description, eid, control, state = cells
                add('AUT_REQUIREMENT', path, [key], state, description, [eid] if eid != '-' else [],
                    ['AUT_COVERAGE_REVIEW'] if state == 'REVIEW' else [state],
                    control_ref=control, source_line=number)
            if path == PLAN and re.match(r'^\| H\d{2}\.\d{2} ', line):
                key, layer, refs, detail, weight, state = [v.strip() for v in line.strip('|').split('|')]
                add('PLAN_PACKAGE', path, [key], state, detail, ids(*(int(x) for x in refs.split(','))),
                    ['PACKAGE_SCOPE_REVIEW'], layer=layer, candidate_weight=weight, source_line=number)
            if path == PLAN and re.match(r'^\| [ME]\d{2} ', line):
                cells = [v.strip() for v in line.strip('|').split('|')]
                if len(cells) in (3, 4):
                    add('VERTICAL_DELIVERY' if cells[0].startswith('E') else 'MODULE', path,
                        [cells[0]], 'NOT_ASSESSED', cells[1:], (), ['SCOPE_AND_ACCEPTANCE_REVIEW'], source_line=number)
            if path == PLAN and re.match(r'^- EXEC-\d{6}-A\d{2}-T\d{2}:', line):
                key, detail = line[2:].split(':', 1)
                add('EXEC_SUBACTIVITY', path, [key], 'SOURCE_TEXT', detail.strip(), [key[:11]],
                    ['SUBACTIVITY_EVIDENCE_REVIEW'], source_line=number)
            if path == HANDOFF and (line.startswith('PT01 ') or line.startswith('G01 ') or 'A01 EXEC×executor' in line):
                text = line[line.index('A01 EXEC×executor'):] if 'A01 EXEC×executor' in line else line
                for item in re.split(r';\s*', text):
                    match = re.match(r'^(A|PT|G)(\d{2})\s+(.+)', item)
                    if match:
                        prefix, num, detail = match.groups()
                        add({'A':'AUTOMATION_FRONT','PT':'TECHNICAL_PENDING','G':'GLOBAL_GATE'}[prefix],
                            path, [prefix + num], 'SOURCE_TEXT', detail, (), ['SOURCE_REQUIREMENT_REVIEW'], source_line=number)
    migration_kinds = {'LEGACY_ACTIVITY', 'MASTER_PENDING', 'AUT_REQUIREMENT',
                       'AUTOMATION_FRONT', 'TECHNICAL_PENDING', 'PLAN_PACKAGE',
                       'EXEC_SUBACTIVITY', 'VERTICAL_DELIVERY'}
    migration_queue = [
        {'kind': row['kind'], 'source': row['source'], 'original_ref': row['origin_ref'],
         'candidate_exec_refs': row['candidate_exec_refs'], 'detail': row['detail'],
         'disposition': 'HOLD_EQUIVALENCE_REVIEW' if row['candidate_exec_refs']
                        else 'HOLD_CANONICAL_MAPPING',
         'canonical_id': None, 'original_identity_preserved': True}
        for row in records if row['kind'] in migration_kinds]
    formal_plan_queue = [
        {'id': row['origin_ref'][0], 'population': row['population'],
         'candidate_exec_refs': row['candidate_exec_refs'],
         'holds': row['holds'], 'formal_closure': False}
        for row in records if row['kind'] == 'EXEC']
    # Preserve canonical and original identities in one candidate plan projection.
    # Unresolved identities are obligations, not newly allocated EXECs.
    plan_projection = {
        'source_commit': sha,
        'ledger_version': ledger['version'],
        'canonical_execution_ids': sorted(known),
        'formal_obligations': formal_plan_queue,
        'unresolved_identity_obligations': migration_queue,
        'historical_snapshots_preserved': True,
        'publication_status': 'HOLD_AUTHENTICATED_AUDIT_AND_EQUIVALENCE',
        'canonical_writeback': False,
    }
    # Functional acceptance is scoped to the obligation, not immutable file identity.
    # This is an evidence review policy, never an automatic approval.
    historical_ci_refs = {}
    for eid, entry in sorted(direct.items()):
        history = entry.get('historical_reconciliation')
        ref = history.get('subsequent_ci') if isinstance(history, dict) else None
        if not isinstance(ref, dict) or not isinstance(ref.get('covers'), list):
            continue
        if (type(ref.get('run_id')) is int and ref['run_id'] > 0
                and type(ref.get('job_id')) is int and ref['job_id'] > 0
                and eid in ref.get('covers', [])):
            historical_ci_refs[eid] = {
                'run_id': ref['run_id'], 'job_id': ref['job_id'],
                'covers': ref['covers'], 'recorded_tests': ref.get('tests'),
                'recorded_validator': ref.get('validator'),
                'source': 'registers/execution/r.e.execution-ledger.register.json', 'verification': 'RECORDED_REFERENCE_REQUIRES_SCOPE_CHECK'}
    functional_review = []
    for row in records:
        if row['kind'] not in migration_kinds | {'EXEC', 'EXEC_CRITERION',
                'LEGACY_CRITERION', 'GLOBAL_GATE', 'MODULE', 'PILOT',
                'PILOT_DELIVERABLE', 'POLICY', 'NORMATIVE_REQUIREMENT',
                'NORMATIVE_SOURCE', 'PILOT_NORMATIVE', 'ARTIFACT_STAGE',
                'REGISTER_RECONCILIATION', 'CONTROL_FILE',
                'BRANCH', 'BRANCH_ARTIFACT_OCCURRENCE'}:
            continue
        integrity_required = row['kind'] in {
            'GLOBAL_GATE', 'POLICY', 'REGISTER_RECONCILIATION',
            'BRANCH', 'BRANCH_ARTIFACT_OCCURRENCE', 'NORMATIVE_SOURCE'}
        functional_review.append({
            'kind': row['kind'], 'source': row['source'],
            'original_ref': row['origin_ref'],
            'candidate_exec_refs': row['candidate_exec_refs'],
            'recorded_status': row['recorded_status'],
            'acceptance_basis': 'CURRENT_FUNCTIONAL_OUTCOME',
            'reuse_existing_evidence': True,
            'historical_ci_refs': [historical_ci_refs[eid] for eid in row['candidate_exec_refs']
                                   if eid in historical_ci_refs],
            'require_scope_matched_evidence': True,
            'integrity_review': 'REQUIRED' if integrity_required else 'ASSESS_APPLICABILITY',
            'disposition': 'REVIEW_EVIDENCE_AND_RESIDUAL',
            'formal_closure': False})
    counts = Counter(r['kind'] for r in records)
    for kind, expected in [('AUT_REQUIREMENT', 120), ('AUTOMATION_FRONT', 18),
                           ('TECHNICAL_PENDING', 24), ('GLOBAL_GATE', 20),
                           ('MODULE', 12), ('VERTICAL_DELIVERY', 12)]:
        if counts[kind] != expected:
            findings.append({'source': 'documented_scope', 'kind': kind, 'expected': expected, 'observed': counts[kind]})
    for row in records:
        row['source'] = sources.get(row['source'], {}).get('path', row['source'])
    return {'status': 'HOLD_REVIEW', 'scope': 'KNOWN_SOURCE_CENSUS_ONLY', 'source_commit': sha,
            'ledger_version': ledger['version'], 'sources': sources, 'counts_by_population': dict(sorted(counts.items())),
            'criteria_status_counts': dict(sorted(criteria_count.items())),
            'exec_population_counts': dict(Counter(r['population'] for r in records if r['kind'] == 'EXEC')),
            'master_front_count': len(fronts), 'legacy_activity_count': len(activities),
            'declared_active_open': plans[-1].get('remaining'),
            'observed_active_open': sum(r.get('population') == 'ACTIVE_OPEN' for r in records),
            'branch_count': len(branches), 'm02_occurrence_proof_complete': bool(proof.get('complete')),
            'migration_queue': migration_queue, 'formal_plan_queue': formal_plan_queue,
            'active_plan_projection': plan_projection,
            'functional_acceptance_review': functional_review,
            'counts_additive': False, 'record_count': len(records), 'records': records, 'findings': findings,
            'uncovered_scope': ['semantic equivalence and residual EXEC authorization',
                                'historical product atomic activities and source packages not present in operational registers',
                                'externally supplied ZIPs, source licences and native Excel acceptance',
                                'issues/PRs and branches outside approved operational census; excluded branch remains isolated',
                                'complete policy-to-requirement-to-test evidence and independent audit'],
            'global_completeness_certified': False, 'formal_closure': False, 'canonical_writeback': False}


def build(root, m02, sha, direct, planned, controls, absorption, operational=None):
    from validators.validate_registers import pilot_relationship_diagnostics
    from validators.register_versions import latest
    paths = {name: name for name in (LEDGER, MASTER, WORK, RECONCILIATION, HANDOFF, PLAN)}
    for logical, name in ((ACTIVITIES, 'activity-registry'), (PILOTS, 'pilot-registry'), (NORMS, 'normative-matrix')):
        paths[logical] = latest(root, name).relative_to(Path(root)).as_posix()
    data, sources = read_snapshot(root, sha, paths)
    report_raw = (Path(m02) / 'report.json').read_bytes()
    report = json.loads(report_raw)
    sources['program/automation-inventory.json'] = {'sha256': digest(json.dumps(controls, ensure_ascii=False, indent=1).encode('utf-8') + b'\n'), 'commit': sha}
    sources['m02/report.json'] = {'sha256': digest(report_raw), 'commit': sha}
    for name in ('g04-disposition.json', 'g08-proof.json'):
        sources['m02/' + name] = {'sha256': report['files'][name], 'commit': sha}
    return enumerate_pending(data, direct, planned, report,
                             verified_report_file(m02, report, 'g04-disposition.json'),
                             verified_report_file(m02, report, 'g08-proof.json'),
                             controls, pilot_relationship_diagnostics(data[WORK], data[MASTER]),
                             sources, sha, absorption, operational)
