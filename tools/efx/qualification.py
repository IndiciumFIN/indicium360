"""Per-criterion technical evidence. No votes, closure or canonical mutations.

Scoped rules: EXEC-000067, EXEC-000069, EXEC-000073, EXEC-000074, EXEC-000075,
EXEC-000082, EXEC-000090, EXEC-000091, EXEC-000095. Partial evidence only.
"""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest
from collections import Counter, namedtuple
from tools.efx.delivery_matrix import CRITERIA, REGISTER, LEDGER, REQUIRED

# The scope is deliberately narrower than an entire EXEC. Each case names a
# specific assertion. A file mentioning an identifier is never sufficient.
P = 'tools.efx.test_p0.'
M = 'tools.efx.test_delivery_matrix.DeliveryMatrixTests.test_'
A = 'tools.program.test_program_run.Tests.test_'
I = 'tools.efx.test_intelligence.Intelligence.test_'
O = 'tools.efx.test_file_ownership.FileOwnershipTests.test_'
RULES = {
    71: ('Propriedade primária, consumidores e rejeição de vínculos inconsistentes',
         'tools/efx/intelligence.py', ['every_tracked_file_registered','every_file_has_declared_owner'],
         O+'ownership_with_consumers', O+'ownership_conflict'),
    92: ('Identidade e colisões de aliases em renomeações',
         'tools/efx/intelligence.py', ['artifact_identity_unique', 'identity_no_collision'],
         I+'alias', I+'conflict'),
    93: ('Resolução de referências e detecção de órfãos',
         'tools/efx/intelligence.py', ['references_resolve', 'individualized_refs_resolve', 'changed_references_complete'],
         I+'reference', I+'orphan'),
    94: ('Classificação de scripts, testes e workflows sem presumir cobertura',
         'tools/efx/intelligence.py', ['functional_inventory_runs', 'discovered_scripts_tests_workflows'],
         I+'discovery', I+'no_inferred_coverage'),
    96: ('Contrato de resultados e rejeição de aprovação pelo executor',
         'tools/efx/intelligence.py', ['kernel_contract_loads', 'executor_and_auditor_are_distinct'],
         I+'review', I+'forgery'),
    67: ('Isolamento da execução de PR e detecção de referências',
         'tools/efx/__main__.py', [],
         P+'Controls.test_candidate_execution_scope_accepts_pr_merge_without_accepting_main',
         'tools.efx.test_engine.EngineTests.test_dynamic_main_references'),
    69: ('Referência operacional preservada e rejeição de tag divergente',
         'tools/efx/stages.py', [],
         'tools.efx.test_pilot_baseline.PilotBaselineTests.test_reads_preserved_tag',
         'tools.efx.test_pilot_baseline.PilotBaselineTests.test_moved_tag'),
    73: ('Reconciliação do contador e rejeição de população inválida',
         'tools/efx/counter.py', [],
         P+'Controls.test_counter_reconciliation_is_stable_after_patch',
         P+'CounterValidation.test_invalid_active_population'),
    74: ('Rastreabilidade da proposta e recusa de aprovação por menção',
         'tools/program/pr_trace.py', ['traceability_computed'],
         'tools.program.test_pr_trace.TraceTests.test_scope',
         'tools.program.test_pr_trace.TraceTests.test_evidence_is_not_approval'),
    75: ('Censo de critérios e recusa de aprovação sem prova',
         'tools/efx/delivery_matrix.py', ['independent_git_population_matches','completeness_tracks_population'],
         M+'each_execution_carries_the_thirteen_criteria',
         M+'approval_without_verified_evidence_does_not_close'),
    82: ('Conferência dos arquivos reais de isolamento e rejeição de provas incompletas',
         'tools/program/program_run.py', [],
         A+'exec082_bind_actual_inputs', A+'isolation_audit_never_promotes_incomplete_evidence'),
    90: ('Inventário determinístico e controle da identidade do inventário',
         'tools/execution/orchestrator.py', ['inventory_deterministic','inventory_covers_git_tree'],
         P+'Controls.test_inventory_kernel_binding_is_fingerprinted_but_unqualified',
         P+'Controls.test_inventory_kernel_binding_rejects_unpinned_inventory'),
    91: ('Transação candidata idempotente e isolamento de falha',
         'tools/efx/registers.py', ['candidate_transaction_idempotent','candidate_transaction_validates'],
         P+'Transaction.test_empty_validated_transaction_exports_empty_patch',
         P+'Transaction.test_no_file_written_when_one_proposal_fails'),
    95: ('Invalidação transitiva do checkpoint e rejeição de ciclos',
         'tools/efx/checkpoints.py', ['dependency_graph_acyclic_and_resolved', 'diff_impact_expanded'],
         P+'Checkpoints.test_dependency_change_invalidates_transitively_only',
         P+'Checkpoints.test_cycle_rejected'),
}


# EXEC-000075: criterion-specific routing, not evidence of execution.
# Reuse the existing qualification pipeline; missing scope-specific proof is HOLD.
CRITERION_ROUTES = {
    'CHK-01': ('scope_confirmation', 'HUMAN_ASSISTED'),
    'CHK-02': ('activity_reconciliation', 'AUTOMATED_CANDIDATE'),
    'CHK-03': ('artifact_identity', 'AUTOMATED_CANDIDATE'),
    'CHK-04': ('dependency_satisfaction', 'AUTOMATED_CANDIDATE'),
    'CHK-05': ('reuse_assessment', 'AUTOMATED_CANDIDATE'),
    'CHK-06': ('contract_validation', 'AUTOMATED_CANDIDATE'),
    'CHK-07': ('functional_implementation', 'AUTOMATED_CANDIDATE'),
    'CHK-08': ('positive_negative_tests', 'AUTOMATED_CANDIDATE'),
    'CHK-09': ('completed_ci_evidence', 'AUTOMATED_CANDIDATE'),
    'CHK-10': ('exception_review', 'HUMAN_ASSISTED'),
    'CHK-11': ('register_reconciliation', 'AUTOMATED_CANDIDATE'),
    'CHK-12': ('independent_approval', 'HUMAN_REQUIRED'),
    'CHK-13': ('specific_acceptance', 'AUTOMATED_CANDIDATE'),
}


# EXEC-000075: existing executor checks relevant to a criterion, but narrower
# than its full acceptance requirement. Never promote these diagnostics to PASS.
STRUCTURAL_BINDINGS = {
    (74, 'CHK-02'): ('every_group_has_explicit_reference', 'grouped_identifiers_are_individual'),
    (71, 'CHK-03'): ('every_tracked_file_registered',),
    (72, 'CHK-03'): ('registered_paths_exist',),
    (73, 'CHK-03'): ('register_paths_unique', 'register_fingerprints_current'),
    (90, 'CHK-03'): ('inventory_deterministic', 'inventory_covers_git_tree'),
    (92, 'CHK-03'): ('artifact_identity_unique', 'renames_have_recorded_aliases'),
    (95, 'CHK-04'): ('dependency_graph_acyclic_and_resolved',),
    (93, 'CHK-04'): ('references_resolve',),
    (70, 'CHK-05'): ('duplicates_classified_by_hash', 'copies_justified'),
    (77, 'CHK-06'): ('validators.validate_registers', 'validators.inventory_checkpoints'),
    (96, 'CHK-06'): ('kernel_contract_loads',),
}


def structural_diagnostic(required, checks):
    if not required:
        return 'HOLD_SPECIFIC_BINDING'
    if any(name not in checks or checks[name].get('observed') is None for name in required):
        return 'HOLD_MISSING_OBSERVATION'
    if any(checks[name].get('ok') is not True for name in required):
        return 'HOLD_CHECK_FAILED'
    return 'DIAGNOSTIC_PASS_NOT_ACCEPTANCE'


# Explicit register checks: never accept an empty set (vacuous truth).
REGISTER_CHECKS = {
    73: ('register_paths_unique', 'register_fingerprints_current'),
    91: ('candidate_transaction_idempotent', 'candidate_transaction_validates'),
}


def register_scope_verified(eid, checks, pointers, reconciled):
    required = REGISTER_CHECKS.get(int(eid.split('-')[-1]), ())
    return (reconciled is True and len(pointers) == len(POINTERS)
            and all(eid in p.get('execution_ids', []) for p in pointers)
            and structural_diagnostic(required, checks) == 'DIAGNOSTIC_PASS_NOT_ACCEPTANCE')


def criterion_route(eid, cid, rule, qualification, checks=None):
    """Route each criterion without treating a route or file mention as proof."""
    family, mode = CRITERION_ROUTES[cid]
    scoped = bool(rule and (cid == 'CHK-08' or (cid == 'CHK-07' and rule[2])))
    counters = bool(rule and cid == 'CHK-11' and eid in ('EXEC-000073', 'EXEC-000091'))
    mechanism = ('decision' if scoped else 'counters_match' if counters else None)
    structural = STRUCTURAL_BINDINGS.get((int(eid.split('-')[-1]), cid), ())
    return {
        'structural_check_refs': list(structural),
        'structural_validator_ref': 'tools.efx.qualification:structural_diagnostic' if structural else None,
        'structural_executor_ref': 'tools.efx.executors:exec_%03d' % int(eid.split('-')[-1]) if structural else None,
        'structural_status': structural_diagnostic(structural, checks or {}),
        'family': family, 'mode': mode,
        'mechanism': mechanism,
        'validator_ref': ('tools.efx.qualification:' + mechanism) if mechanism else None,
        'implementation_ref': rule[1] if scoped else None,
        'test_refs': list(rule[3:]) if scoped else [],
        'required_checks': list(REGISTER_CHECKS[int(eid.split('-')[-1])]) if counters else
                           list(rule[2]) if scoped and cid == 'CHK-07' else [],
        'register_refs': list(POINTERS) if counters else [],
        'acceptance_requirement': REQUIRED[cid],
        'approval_policy': 'AUTHORIZED_REVIEW_REQUIRED',
        'binding_status': 'SCOPED_BINDING' if mechanism else 'HOLD_SPECIFIC_BINDING',
        'execution_status': ('SCOPED_VERIFIED' if qualification == 'SCOPED_VERIFIED'
                             else 'HOLD_NOT_VERIFIED'),
        'formal_closure': False,
    }


# EXEC-000075: inventory existing references even for historical EXECs.
# A candidate reference is not a scope-specific validator or executed evidence.
def reconciliation_candidates(item, cid):
    fields = {'CHK-02': ('linked_items',), 'CHK-03': ('code',),
              'CHK-04': ('dependencies',), 'CHK-05': ('reuse',),
              'CHK-06': ('code',), 'CHK-07': ('code',),
              'CHK-08': ('tests',), 'CHK-09': ('ci_steps',),
              'CHK-13': ('tests',)}
    return {key: item[key] for key in fields.get(cid, ()) if item.get(key)}


# Historical review references are candidates, never executor results.
# EXEC-000048 retains responsibility for review of EXEC-000001.
HISTORICAL_REVIEW_REFS = {
    'EXEC-000001': {
        'CHK-01': ('tools/efx/qualification.py', 'inspect_execution'),
        'CHK-02': ('validators/validate_registers.py', 'validate_execution_hierarchy'),
        'CHK-03': ('tools/efx/qualification.py', 'diagnostic_inputs'),
        'CHK-04': ('tools/efx/qualification.py', 'dependency_gaps'),
        'CHK-05': ('tools/efx/qualification.py', 'reconciliation_candidates'),
        'CHK-06': ('tools/efx/qualification.py', 'inspect_execution'),
        'CHK-07': ('tools/execution/orchestrator.py', 'reconciliation_diagnostics'),
        'CHK-08': ('tools/efx/qualification.py', 'focused_cases'),
        'CHK-09': ('tools/efx/qualification.py', 'qualify'),
        'CHK-10': ('tools/efx/qualification.py', 'inspect_execution'),
    },
}


def historical_review_candidate(eid, cid):
    ref = HISTORICAL_REVIEW_REFS.get(eid, {}).get(cid)
    if ref is None:
        return {}
    return {'historical_review': {'review_owner': 'EXEC-000048',
                                  'artifact': ref[0], 'symbol': ref[1],
                                  'status': 'HOLD_CANDIDATE_REVIEW',
                                  'formal_closure': False}}


def reconciliation_status(route, candidates):
    if route['mechanism']:
        return 'SCOPED_BINDING'
    if route['structural_check_refs']:
        return 'DIAGNOSTIC_BINDING'
    if route['mode'] == 'HUMAN_REQUIRED':
        return 'HUMAN_REQUIRED'
    if candidates:
        return 'HOLD_CANDIDATE_REVIEW'
    return 'HOLD_NO_IDENTIFIED_MECHANISM'


def digest(data):
    return hashlib.sha256(data).hexdigest()


def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(',', ':')).encode()


def check_source(repo, path):
    file = repo.root / path
    if file.is_symlink() or file.resolve() != repo.root.resolve() / path:
        raise ValueError('UNSAFE_SOURCE:' + path)
    raw = file.read_bytes()
    if raw != repo.git('show', 'HEAD:' + path):
        raise ValueError('UNCOMMITTED_SOURCE:' + path)
    return digest(raw)


def focused_cases(names):
    """Run exact cases, rejecting no-op selection, skips and expected failures."""
    import contextlib
    import io
    sys.path.insert(0, str(Path.cwd() / 'tools/program'))
    records = {}
    for name in names:
        suite = unittest.defaultTestLoader.loadTestsFromName(name)
        class Result(unittest.TestResult):
            def addSuccess(self, test):
                super().addSuccess(test)
                successes.append(test.id())
        successes = []
        with contextlib.redirect_stdout(io.StringIO()):
            result = suite.run(Result())
        if not result.wasSuccessful() or result.testsRun != 1 or successes != [name]:
            raise ValueError('UNPROVEN_TEST:' + name + repr(result.errors + result.failures)[:500])
        records[name] = 'PASS'
    return records


def index(rows, key):
    data = {r[key]: r for r in rows}
    if len(data) != len(rows):
        raise ValueError('DUPLICATE_' + key)
    return data


def decision(criterion, required, checks, tests, passed):
    if len(tests) != 2 or len(set(tests)) != 2 or not all(passed.get(t) == 'PASS' for t in tests):
        return False
    if criterion == 'CHK-08':
        return True
    if criterion != 'CHK-07' or not required:
        return False
    return all(k in checks and checks[k]['ok'] is True
               and checks[k].get('observed') is not None for k in required)


POINTERS = ('planning/p.m.master-plan.plan.json',
            'registers/work-status/r.w.artifact-work-status.register.json',
            'registers/r.r.register-reconciliation.register.json')


def counters_match(pointers, version, counts, declared, opened):
    return (len(pointers) == len(POINTERS) and declared == opened
            and all(p.get('version', p.get('ledger_version')) == version
                    and p.get('status_counts') == counts
                    and p.get('declared_remaining') == declared
                    and p.get('open_by_status') == opened for p in pointers))


DiagnosticInputs = namedtuple('DiagnosticInputs', 'population closed links files work reuse tree')
REUSE_REPORT = 'audit/au.r.control-reuse-assessment.report.json'


def child_gaps(row):
    for key in ('subactivities', 'remaining_activities'):
        for child in row.get(key, []):
            if child.get('status') != 'CONCLUIDO' or not child.get('evidence'):
                yield child['id']
            yield from child_gaps(child)


def dependency_gaps(eid, population, closed):
    """Report open transitive dependencies even when an intermediate row is merged."""
    seen, gaps = set(), set()

    def visit(node, stack):
        if node in stack:
            gaps.add('CYCLE:' + node)
        elif node not in population:
            gaps.add('UNKNOWN:' + node)
        elif node not in seen:
            seen.add(node)
            if node != eid and node not in closed:
                gaps.add('OPEN:' + node)
            for dep in population[node].get('dependencies') or []:
                visit(dep, stack | {node})

    visit(eid, set())
    return sorted(gaps)


def mutual_snapshot_proofs(repo, work, tree):
    """Resolve cyclic register identities using the existing full tree audit.

    The three registers record the preceding tree by design; a current blob
    cannot be written into its own content. Never exempt a path by name alone.
    Keep the recorded blob intact and prove both sides of the snapshot.
    """
    from tools.efx.intelligence import MUTUAL, OWNERSHIP
    from tools.efx.inventory_sync import INVENTORY, STATUS
    from tools.efx.tree_reconciliation import audit
    from validators.inventory_checkpoints import inventory_fingerprints
    head = repo.git('rev-parse', 'HEAD').decode().strip()
    for path in (*MUTUAL, OWNERSHIP):
        check_source(repo, path)
    report = audit(repo.root, head)
    if not report['ok'] or report['head'] != head:
        return {}
    inventory = repo.json(INVENTORY)
    status = repo.json(STATUS)
    expected = inventory_fingerprints(inventory, status, (repo.root / INVENTORY).read_bytes())
    if any(r.get('stage_fingerprints', {}).get('inventory') != expected[r['path']]
           for r in status['artifacts']):
        return {}
    source = report['inventory_commit']
    source_tree = repo.tree(source)
    proofs = {}
    for path in MUTUAL:
        current = tree.get(path)
        previous = source_tree.get(path)
        recorded = work.get(path, {}).get('blob_sha')
        if current and previous and current[0] == previous[0] and previous[1] == recorded:
            proofs[path] = {'method': 'VERIFIED_MUTUAL_SNAPSHOT', 'head': head,
                            'snapshot_commit': source, 'snapshot_tree': report['inventory_tree_sha'],
                            'registered_blob': recorded, 'current_blob': current[1],
                            'tree_audit': 'PASS', 'inventory_fingerprints': 'PASS'}
    return proofs


def artifact_identity_proof(path, artifact, blob, head):
    """Check direct identities or a content-bound mutual snapshot proof."""
    from tools.efx.intelligence import MUTUAL
    recorded = artifact.get('blob_sha')
    result = {'path': path, 'commit': head, 'blob': blob, 'registered_blob': recorded,
              'identity_matches': bool(blob and recorded == blob),
              'method': 'DIRECT_GIT_BLOB' if blob and recorded == blob else 'HOLD'}
    proof = artifact.get('_mutual_snapshot_proof') or {}
    if (not result['identity_matches'] and blob and recorded and path in MUTUAL
            and proof.get('method') == 'VERIFIED_MUTUAL_SNAPSHOT'
            and proof.get('head') == head and proof.get('current_blob') == blob
            and proof.get('registered_blob') == recorded
            and proof.get('tree_audit') == 'PASS' and proof.get('inventory_fingerprints') == 'PASS'
            and proof.get('snapshot_commit') and proof.get('snapshot_tree')):
        result.update(identity_matches=True, method='VERIFIED_MUTUAL_SNAPSHOT',
                      snapshot_proof=proof)
    return result


def diagnostic_inputs(repo, matrix):
    from tools.efx.official_linkage import _population
    from tools.efx.delivery_matrix import LINKAGE, _closed
    from tools.efx.intelligence import OWNERSHIP
    from tools.efx.executors import WORK
    population = _population(repo.ledger)
    if set(matrix) != set(population) or set(matrix) != {'EXEC-%06d' % i for i in range(1, 98)}:
        raise ValueError('INVALID_EXECUTION_POPULATION')
    closed, links, files = set(), {}, {}
    for eid, row in population.items():
        criteria = index(row['formal_closure_check']['criteria'], 'id')
        if set(criteria) != set(CRITERIA) or set(index(matrix[eid]['criteria'], 'id')) != set(CRITERIA):
            raise ValueError('INVALID_LEDGER_CRITERIA:' + eid)
        for entry in matrix[eid]['criteria']:
            stored = criteria[entry['id']]
            if (entry['status'] != stored['status'] or entry['evidence'] != (stored.get('evidence') or [])
                    or entry['closed'] != _closed(stored, repo.root)):
                raise ValueError('STALE_MATRIX_CRITERION:' + eid + '/' + entry['id'])
        if (row['formal_closure_check']['status'] == 'CONCLUIDO'
                and all(_closed(c, repo.root) for c in criteria.values()) and not list(child_gaps(row))):
            closed.add(eid)
    for binding in repo.json(LINKAGE)['bindings']:
        links.setdefault(binding.get('owner'), []).append(binding)
    for path, row in index(repo.json(OWNERSHIP)['files'], 'path').items():
        files.setdefault(row['owner'], []).append(path)
    tree = repo.tree()
    # Copy records: snapshot proof is ephemeral, not a canonical register mutation.
    work = {path: {k: v for k, v in row.items() if k != '_mutual_snapshot_proof'}
            for path, row in index(repo.json(WORK)['artifacts'], 'path').items()}
    for path, proof in mutual_snapshot_proofs(repo, work, tree).items():
        if path in work:
            work[path]['_mutual_snapshot_proof'] = proof
    return DiagnosticInputs(population, closed, links, files, work,
                   repo.json(REUSE_REPORT)['candidates'], tree)


def inspect_execution(inputs, eid, item, head, root, reconciled, verified=()):
    """Prerequisites only. Never issue approval, infer tests from file names or self-certify CI."""
    from tools.efx.delivery_matrix import _closed
    from validators.validate_registers import validate_audit_opinion, validate_evidence_reference
    population, closed, links, files, work, reuse, tree = inputs
    row = population[eid]
    closure = row['formal_closure_check']
    criteria = index(closure['criteria'], 'id')
    paths = sorted(files.get(eid, []))
    bindings = links.get(eid, [])
    expected = sorted((b['kind'], b['id']) for b in bindings)
    actual = sorted((k, v) for k, values in item['linked_items'].items() for v in values)
    gaps = {cid: [] for cid in CRITERIA}
    if not row.get('activity') and not row.get('scope'):
        gaps['CHK-01'].append('MISSING_SCOPE')
    gaps['CHK-01'].append('OWNER_CONFIRMATION_REQUIRED')
    if not expected or actual != expected or len(set(expected)) != len(expected):
        gaps['CHK-02'].append('MISSING_OR_INCONSISTENT_LINKS')
    for b in bindings:
        if b.get('disposition') != 'RECONCILED' or b.get('official') is not True:
            gaps['CHK-02'].append('UNCONFIRMED:' + b['kind'] + ':' + b['id'])
    gaps['CHK-02'].extend(child_gaps(row))
    if not paths:
        for cid in ('CHK-03', 'CHK-05', 'CHK-06'):
            gaps[cid].append('NO_OWNED_ARTIFACT')
    for path in paths:
        artifact = work.get(path, {})
        blob = tree.get(path, (None, None))[1]
        if not artifact_identity_proof(path, artifact, blob, head)['identity_matches']:
            gaps['CHK-03'].append('MISSING_OR_STALE:' + path)
        decisions = [r for r in reuse if r.get('path') == path and blob
                     and r.get('reviewed_blob_sha') == blob and r.get('rationale')
                     and r.get('decision') in ('REUSE', 'EXTEND', 'CREATE')]
        if len(decisions) != 1:
            gaps['CHK-05'].append('REVIEW_REUSE:' + path)
        if (not blob or artifact.get('blob_sha') != blob
                or artifact.get('stages', {}).get('contract_validation') != 'DONE'
                or not artifact.get('contract_ref')):
            gaps['CHK-06'].append('CONTRACT_UNVERIFIED:' + path)
    gaps['CHK-04'] = dependency_gaps(eid, population, closed)
    if not row.get('dependencies'):
        gaps['CHK-04'].append('CONFIRM_NO_DEPENDENCIES')
    if row.get('reuse_execution_refs'):
        for source in row['reuse_execution_refs']:
            if source not in population or source == eid:
                gaps['CHK-05'].append('INVALID_REUSE:' + source)
    if 'CHK-07' not in verified:
        gaps['CHK-07'].append('MISSING_FUNCTIONAL_PROOF')
    if 'CHK-08' not in verified:
        gaps['CHK-08'].append('MISSING_TEST_PAIR')
    if not item['ci_steps']:
        gaps['CHK-09'].append('NO_DIRECT_CI_STEP')
    gaps['CHK-09'].append('AUTHENTICATE_COMPLETED_RUN_JOB_SHA')
    reservations = criteria['CHK-10'].get('evidence') or []
    for ref in reservations:
        if isinstance(ref, dict) and ref.get('kind') == 'OPEN_RESERVATION':
            gaps['CHK-10'].append('OPEN_RESERVATION')
    gaps['CHK-10'].append('EXCEPTION_REVIEW_REQUIRED')
    if not item['in_active_plan']:
        gaps['CHK-11'].append('OUTSIDE_ACTIVE_PLAN')
    if not reconciled or row.get('status') != item['status']:
        gaps['CHK-11'].append('REGISTER_MISMATCH')
    opinion = closure.get('audit_opinion') or {}
    gaps['CHK-12'].extend(validate_audit_opinion(row, root))
    if (not isinstance(opinion, dict) or opinion.get('audited_commit') != head
            or opinion.get('result') != 'PASS' or opinion.get('blocking_findings') != []):
        gaps['CHK-12'].append('MISSING_CURRENT_CLEAN_OPINION')
    gaps['CHK-12'].append('AUTHENTICATE_INDEPENDENT_APPROVAL')
    for source in row.get('merged_from', []):
        original = population.get(source, {})
        inherited = original.get('formal_closure_check', {}).get('criteria', [])
        if (original.get('status') != 'MERGED' or original.get('merger', {}).get('successor') != eid
                or not inherited or not all(_closed(c, root) for c in inherited)):
            gaps['CHK-13'].append('UNRESOLVED_INHERITANCE:' + source)
        gaps['CHK-13'].extend(child_gaps(original))
    gaps['CHK-13'].append('SPECIFIC_ACCEPTANCE_TEST_REQUIRED')
    for cid, criterion in criteria.items():
        for ref in criterion.get('evidence') or []:
            if not validate_evidence_reference(ref, root):
                gaps[cid].append('UNVERIFIED_EVIDENCE_REFERENCE')
                break
    return gaps


# Candidate work packages are not proof. Each criterion has an explicit
# deliverable and a release condition; approval is separate from code review.
REMEDIATION = {
    'CHK-01': ('CONFIRM_SCOPE', 'Confirmar escopo, exclusões e responsável da EXEC.', 'OWNER_SCOPE'),
    'CHK-02': ('INDIVIDUALIZE_ACTIVITIES', 'Reconciliar subatividades reais, donos e vínculos por critério; rejeitar cópias de modelos.', 'OWNER_MAPPING'),
    'CHK-03': ('RECONCILE_ARTIFACTS', 'Conferir entregáveis, caminho, versão, identidade Git e proprietário.', None),
    'CHK-04': ('RESOLVE_DEPENDENCIES', 'Resolver dependências abertas, ciclos e referências; comprovar cada predecessor.', 'OWNER_NO_DEPENDENCY'),
    'CHK-05': ('REVIEW_REUSE', 'Registrar decisão REUSE, EXTEND ou CREATE com justificativa por blob.', 'OWNER_REUSE'),
    'CHK-06': ('VALIDATE_CONTRACT', 'Vincular contrato versionado, executar validador e registrar resultado do escopo.', None),
    'CHK-07': ('IMPLEMENT_VALIDATE', 'Implementar requisito funcional específico e executar validação do escopo.', None),
    'CHK-08': ('EXECUTE_TEST_PAIR', 'Executar testes positivos e negativos específicos, com resultados reproduzíveis.', None),
    'CHK-09': ('AUTHENTICATE_CI', 'Vincular run concluído, job, SHA e resultado autenticados; não usar a própria execução em andamento.', None),
    'CHK-10': ('REVIEW_EXCEPTIONS', 'Registrar ressalvas, decisões, impactos e condições de encerramento.', 'OWNER_EXCEPTION'),
    'CHK-11': ('RECONCILE_REGISTERS', 'Reconciliar Master, Ledger, Counter e vínculos; validar transação candidata.', None),
    'CHK-12': ('INDEPENDENT_REVIEW', 'Obter parecer independente sobre SHA, testes e ressalvas, de pessoa autorizada.', 'INDEPENDENT_REVIEWER'),
    'CHK-13': ('EXECUTE_ACCEPTANCE', 'Definir teste de aceite individual da EXEC, executar e tratar heranças.', 'OWNER_ACCEPTANCE'),
}


def remediation_plan(queue, matrix, dependencies, artifacts, head):
    """Create exhaustive work tickets, preserving gates and exact source references."""
    by_exec = {row['execution']: row for row in dependencies}
    owned = {}
    for row in artifacts:
        owned.setdefault(row['owner'], []).append(row)
    tickets = []
    for row in queue:
        eid, cid = row['execution'], row['criterion']
        action, deliverable, reviewer = REMEDIATION[cid]
        deps = by_exec[eid]
        if cid == 'CHK-04' and deps['direct']:
            reviewer = None
        paths = sorted(r['path'] for r in owned.get(eid, []))
        approvals = [reviewer] if reviewer else []
        tickets.append({
            'id': eid + '/' + cid, 'execution': eid, 'criterion': cid,
            'action': action, 'deliverable': deliverable, 'acceptance': REQUIRED[cid],
            'recorded': row['recorded'], 'gaps': row['gaps'],
            'scope_artifacts': paths, 'existing_validator': row.get('validator_ref'),
            'existing_tests': matrix[eid].get('tests') or [],
            'existing_ci_steps': matrix[eid].get('ci_steps') or [],
            'candidate_refs': row.get('candidate_refs', {}),
            'dependency_refs': deps['direct'] if cid == 'CHK-04' else [],
            'reuse_review_paths': sorted(r['path'] for r in owned.get(eid, [])
                                         if r['reuse_status'] == 'HOLD_REUSE_REVIEW') if cid == 'CHK-05' else [],
            'approval_required': approvals,
            'next_gate': ('REVIEW_PROPOSAL' if approvals else 'AUTHENTICATED_CI'
                          if cid == 'CHK-09' else 'IMPLEMENT_AND_TEST'),
            'commit_policy': 'CANDIDATE_ONLY_AFTER_PREVIOUS_CI_AND_LOCAL_VALIDATION',
            'closure_policy': 'AUTHORIZED_EVIDENCE_AND_ACCEPTANCE_REQUIRED',
            'source_commit': head, 'formal_closure': False, 'commit_ready': False,
        })
    identities = [t['id'] for t in tickets]
    if len(set(identities)) != len(queue) or len(tickets) != len(queue):
        raise ValueError('REMEDIATION_POPULATION_MISMATCH')
    return {'tickets': tickets, 'targeted': len(tickets), 'queue_population': len(queue),
            'unrouted': 0, 'approval_proposals': [t['id'] for t in tickets if t['approval_required']],
            'by_action': dict(Counter(t['action'] for t in tickets)),
            'by_gate': dict(Counter(t['next_gate'] for t in tickets)),
            'commit_ready': False, 'formal_closure': False}


def evidence_change_impacts(population, proposed_sha256):
    """Identify hash-bound evidence invalidated by proposed file contents.

    A removed path is represented by None. Never refresh a recorded hash
    automatically; requalification and an authorized decision are required.
    """
    impacts = []
    for eid, row in sorted(population.items()):
        for criterion in row['formal_closure_check']['criteria']:
            for ref in criterion.get('evidence') or []:
                if not isinstance(ref, str) or not ref.startswith('file:') or '#sha256:' not in ref:
                    continue
                path, expected = ref[5:].rsplit('#sha256:', 1)
                if path in proposed_sha256 and proposed_sha256[path] != expected:
                    impacts.append({'execution': eid, 'criterion': criterion['id'],
                                    'recorded': criterion['status'], 'path': path,
                                    'recorded_sha256': expected, 'candidate_sha256': proposed_sha256[path],
                                    'status': 'HOLD_EVIDENCE_REQUALIFICATION'})
    return sorted(impacts, key=lambda r: (r['execution'], r['criterion'], r['path']))


def automation_cycle(inputs, matrix, results, observations, pilots, master,
                     linkage, reconciled, head):
    """Execute read-only candidate controls across the exact criterion population.

    Diagnostics, impact and suggested work are not evidence of implementation
    or acceptance. The current run cannot authenticate its own completion.
    """
    population, closed, _links, files, work, reuse, tree = inputs
    expected = {(eid, cid) for eid in population for cid in CRITERIA}
    indexed = {(r['execution'], r['criterion']): r for r in observations}
    if set(matrix) != set(population) or len(indexed) != len(observations) or set(indexed) != expected:
        raise ValueError('AUTOMATION_POPULATION_MISMATCH')
    owner_by_path = {}
    for eid, paths in files.items():
        for path in paths:
            if eid not in population or path in owner_by_path:
                raise ValueError('AUTOMATION_OWNERSHIP_CONFLICT:' + path)
            owner_by_path[path] = eid
    blob_groups = {}
    for path, (_mode, blob) in tree.items():
        blob_groups.setdefault(blob, []).append(path)
    reuse_by_path = {}
    for decision_row in reuse:
        reuse_by_path.setdefault(decision_row.get('path'), []).append(decision_row)
    artifacts = []
    for path, owner in sorted(owner_by_path.items()):
        blob = tree.get(path, (None, None))[1]
        record = work.get(path, {})
        valid = [r for r in reuse_by_path.get(path, [])
                 if blob and r.get('reviewed_blob_sha') == blob and r.get('rationale')
                 and r.get('decision') in ('REUSE', 'EXTEND', 'CREATE')]
        peers = sorted(p for p in blob_groups.get(blob, []) if p != path)
        artifacts.append({'path': path, 'owner': owner, 'blob': blob,
                          'identity_matches': artifact_identity_proof(path, record, blob, head)['identity_matches'],
                          'identity_proof': artifact_identity_proof(path, record, blob, head),
                          'reuse_decision': valid[0]['decision'] if len(valid) == 1 else None,
                          'reuse_status': 'RECORDED_CANDIDATE' if len(valid) == 1 else 'HOLD_REUSE_REVIEW',
                          'identical_blob_candidates': peers,
                          'classification': record.get('stages', {}).get('classification'),
                          'pilot': record.get('pilot_ref'),
                          'contract_ref': record.get('contract_ref'),
                          'formal_closure': False})
    pilot_rows = []
    for pilot in sorted(pilots, key=lambda row: row['id']):
        if pilot.get('type') == 'UNASSIGNED':
            continue
        refs = {key: pilot.get(key) for key in ('contract_ref', 'validator_ref', 'tests_ref')}
        present = {key: isinstance(ref, str) and ref in tree for key, ref in refs.items()}
        pilot_rows.append({'id': pilot['id'], 'references': refs, 'tracked_references': present,
                           'status': 'CANDIDATE_REVIEW' if all(present.values()) else 'HOLD_MISSING_REFERENCE',
                           'formal_closure': False})
    dependencies = []
    for eid in sorted(population):
        direct = population[eid].get('dependencies') or []
        affected = set()
        stack = [eid]
        while stack:
            current = stack.pop()
            for consumer, row in population.items():
                if current in (row.get('dependencies') or []) and consumer not in affected:
                    affected.add(consumer)
                    stack.append(consumer)
        affected.discard(eid)
        gaps = dependency_gaps(eid, population, closed)
        if not direct:
            gaps.append('CONFIRM_NO_DEPENDENCIES')
        dependencies.append({'execution': eid, 'direct': sorted(direct),
                             'dependent_executions': sorted(affected),
                             'gaps': sorted(set(gaps)),
                             'status': 'HOLD' if gaps else 'DIAGNOSTIC_PASS_NOT_ACCEPTANCE'})
    source_linkage = index(linkage['executions'], 'id')
    register_gaps = []
    if set(source_linkage) != set(population):
        register_gaps.append('LINKAGE_POPULATION_MISMATCH')
    for eid in sorted(population):
        states = {c['id']: c['status'] for c in population[eid]['formal_closure_check']['criteria']}
        if source_linkage.get(eid, {}).get('criterion_statuses') != states:
            register_gaps.append('LINKAGE_CRITERION_MISMATCH:' + eid)
    if not reconciled:
        register_gaps.append('COUNTER_MISMATCH')
    queue = []
    for eid, cid in sorted(expected):
        record = indexed[eid, cid]
        gaps = sorted(set(record['preflight']['gaps']))
        # Preserve the recorded criterion status. No route is an approval.
        if cid == 'CHK-02' and record['recorded'] == 'APROVADO':
            gaps.append('REVIEW_ACTIVITY_INDIVIDUALIZATION')
        if record['recorded'] == 'APROVADO' and not gaps:
            continue
        route = record['validation_route']
        queue.append({'execution': eid, 'criterion': cid, 'recorded': record['recorded'],
                      'mode': route['mode'], 'validator_ref': route.get('validator_ref'),
                      'candidate_refs': record.get('reconciliation_candidates', {}),
                      'gaps': sorted(set(gaps)), 'status': 'HOLD' if gaps else 'REVIEW_CANDIDATE',
                      'formal_closure': False})
    groups = []
    for kind, rows in sorted(master['identifier_reconciliation']['links'].items()):
        for group in sorted(rows, key=lambda row: row['id']):
            refs = sorted(set(group['execution_refs']))
            if not set(refs) <= set(matrix):
                raise ValueError('AUTOMATION_UNKNOWN_GROUP_EXEC:' + group['id'])
            group_criteria = [c for eid in refs for c in matrix[eid]['criteria']]
            groups.append({'kind': kind, 'id': group['id'], 'execution_refs': refs,
                           'criteria': len(group_criteria),
                           'recorded_approved': sum(c['status'] == 'APROVADO' for c in group_criteria),
                           'closed_with_reference': sum(bool(c['closed']) for c in group_criteria),
                           'certified': False})
    run_candidates = [{'execution': eid, 'observed_result': results.get(eid, {}).get('status', 'NOT_RUN'),
                       'ci_steps': matrix[eid].get('ci_steps') or [],
                       'tests': matrix[eid].get('tests') or [],
                       'status': 'HOLD_AUTHENTICATED_COMPLETED_RUN_REQUIRED'} for eid in sorted(matrix)]
    return {'source_commit': head, 'criteria_population': len(expected),
            'queue': queue, 'remediation_plan': remediation_plan(queue, matrix, dependencies, artifacts, head),
            'queue_by_criterion': dict(Counter(r['criterion'] for r in queue)),
            'dependencies': dependencies, 'artifacts': artifacts, 'pilots': pilot_rows,
            'groups': groups, 'ci_candidates': run_candidates,
            'register_reconciliation': {'status': 'HOLD' if register_gaps else 'DIAGNOSTIC_PASS_NOT_ACCEPTANCE',
                                        'gaps': register_gaps},
            'summary': {'executions': len(population), 'artifacts': len(artifacts),
                        'pilots': len(pilot_rows), 'groups': len(groups),
                        'criteria_queued': len(queue),
                        'unowned_artifacts': sorted(set(tree) - set(owner_by_path)),
                        'reuse_review': sum(r['reuse_status'] == 'HOLD_REUSE_REVIEW' for r in artifacts),
                        'pilot_reference_holds': sum(r['status'] == 'HOLD_MISSING_REFERENCE' for r in pilot_rows)},
            'formal_closure': False, 'canonical_writeback': False, 'publication_authorized': False}


def closure_batch(population, formal_plan, observations, cycle, results,
                  verify_reference, commit_available, head):
    """Prepare a reproducible review batch for active, merged and historic obligations.

    A scoped technical result is a candidate partial proposal, not acceptance.
    Historical existence and reciprocal inheritance cannot certify implementation.
    """
    plan = index(formal_plan['items'], 'id')
    if set(plan) != set(population):
        raise ValueError('CLOSURE_BATCH_POPULATION_MISMATCH')
    expected = {(eid, c['id']) for eid, row in population.items()
                for c in row['formal_closure_check']['criteria']}
    observed = {(r['execution'], r['criterion']): r for r in observations}
    ticket_rows = cycle['remediation_plan']['tickets']
    tickets = {(r['execution'], r['criterion']): r for r in ticket_rows}
    queue = {(r['execution'], r['criterion']) for r in cycle['queue']}
    if (len(observed) != len(observations) or set(observed) != expected
            or len(tickets) != len(ticket_rows) or set(tickets) != queue
            or not queue <= expected):
        raise ValueError('CLOSURE_BATCH_CRITERION_MISMATCH')
    active = {eid for eid, row in plan.items() if row['lane'] == 'EXECUTION_QUEUE'}
    if set(results) != active:
        raise ValueError('CLOSURE_BATCH_EXECUTOR_MISMATCH')
    refs = {}
    dossiers, proposals, decisions, failed = [], [], [], []
    for eid in sorted(population):
        row, lane = population[eid], plan[eid]
        successor = (row.get('merger') or {}).get('successor')
        reciprocal = (successor in population and eid in
                      (population[successor].get('merged_from') or [])) if successor else None
        review_refs = lane['review_refs']
        if lane['lane'] == 'MERGED_REVIEW' and (not reciprocal or review_refs != [successor]):
            raise ValueError('CLOSURE_BATCH_INHERITANCE_MISMATCH:' + eid)
        if lane['lane'] == 'HISTORICAL_REVIEW' and (not review_refs or not set(review_refs) <= set(population)):
            raise ValueError('CLOSURE_BATCH_HISTORICAL_OWNER_MISSING:' + eid)
        historical = row.get('commit')
        history_available = bool(historical and commit_available(historical))
        result = results.get(eid, {})
        for check in result.get('checks', []):
            if not check['ok']:
                failed.append({'execution': eid, **check})
        criteria = []
        for criterion in row['formal_closure_check']['criteria']:
            cid = criterion['id']
            item = observed[eid, cid]
            if criterion['status'] != item['recorded']:
                raise ValueError('CLOSURE_BATCH_STALE_CRITERION:' + eid + '/' + cid)
            proofs = []
            for reference in criterion.get('evidence') or []:
                if isinstance(reference, str):
                    if reference not in refs:
                        refs[reference] = bool(verify_reference(reference))
                    verified = refs[reference]
                else:
                    verified = False
                proofs.append({'reference': reference, 'verified': verified})
            if criterion['status'] == 'APROVADO' and (not proofs or not all(r['verified'] for r in proofs)):
                raise ValueError('CLOSURE_BATCH_EVIDENCE_DRIFT:' + eid + '/' + cid)
            ticket = tickets.get((eid, cid))
            if ticket and ticket['approval_required']:
                decisions.append({'execution': eid, 'criterion': cid, 'lane': lane['lane'],
                                  'request': ticket['deliverable'], 'reviewers': ticket['approval_required'],
                                  'gaps': ticket['gaps'], 'decision': 'PENDING',
                                  'review_refs': review_refs, 'ticket_ref': ticket['id'],
                                  'formal_closure': False})
            if item['qualification'] == 'SCOPED_VERIFIED' and criterion['status'] != 'APROVADO':
                if not item.get('scope') or not item.get('residual'):
                    raise ValueError('CLOSURE_BATCH_UNSCOPED_PROPOSAL:' + eid + '/' + cid)
                proposals.append({'execution': eid, 'criterion': cid, 'recorded': criterion['status'],
                                  'proposed': 'PARCIAL' if criterion['status'] == 'PENDENTE' else criterion['status'],
                                  'scope': item['scope'], 'implementation': item.get('implementation'),
                                  'cases': item.get('cases', []), 'required_checks': item.get('required_checks', []),
                                  'pointers': item.get('pointers', []), 'residual': item['residual'],
                                  'approval': 'PENDING_INDIVIDUAL_REVIEW', 'source_commit': head,
                                  'formal_closure': False})
            criteria.append({'id': cid, 'recorded': criterion['status'],
                             'qualification': item['qualification'], 'proofs': proofs,
                             'ticket_ref': ticket['id'] if ticket else None,
                             'formal_closure': False})
        dossiers.append({'execution': eid, 'lane': lane['lane'], 'review_refs': review_refs,
                         'historical_commit': historical, 'historical_commit_available': history_available,
                         'successor': successor, 'merge_reciprocal': reciprocal,
                         'inherited': row.get('merged_from') or [],
                         'executor_status': result.get('status', 'NOT_ACTIVE_REVIEW_ONLY'),
                         'criteria': criteria, 'source_commit': head, 'formal_closure': False})
    return {'source_commit': head, 'dossiers': dossiers, 'proposals': proposals,
            'approval_requests': decisions, 'failed_checks': failed,
            'summary': {'executions': len(dossiers), 'criteria': len(expected),
                        'lanes': dict(Counter(r['lane'] for r in dossiers)),
                        'tickets': len(tickets), 'unrouted': 0,
                        'scoped_proposals': len(proposals),
                        'new_partial_proposals': sum(r['recorded'] == 'PENDENTE' for r in proposals),
                        'approval_requests': len(decisions),
                        'unique_file_references': sum(r.startswith('file:') for r in refs),
                        'verified_file_references': sum(r.startswith('file:') and ok for r, ok in refs.items()),
                        'merged_reciprocal': sum(r['merge_reciprocal'] is True for r in dossiers),
                        'historical_commits_available': sum(r['lane'] == 'HISTORICAL_REVIEW' and
                                                           r['historical_commit_available'] for r in dossiers),
                        'failed_checks': len(failed), 'formal_closures': 0},
            'canonical_writeback': False, 'publication_authorized': False, 'formal_closure': False}


def qualify(repo, head, results, projection):
    if repo.git('rev-parse', 'HEAD').decode().strip() != head or projection['source_commit'] != head:
        raise ValueError('QUALIFICATION_COMMIT_MISMATCH')
    if os.getenv('GITHUB_ACTIONS') == 'true' and os.environ['GITHUB_SHA'] != head:
        raise ValueError('QUALIFICATION_RUN_MISMATCH')
    from tools.efx.executors import OPEN
    if set(results) != {r['id'] for r in repo.plan['items'] if r['status'] in OPEN}:
        raise ValueError('MISSING_EXECUTOR_RESULTS')
    matrix = index(repo.json(REGISTER)['executions'], 'id')
    criteria = projection['criteria']
    keyed = {(c['execution'], c['criterion']): c for c in criteria}
    expected = {(eid, cid) for eid in matrix for cid in CRITERIA}
    if len(criteria) != len(keyed) or set(keyed) != expected or not set(results) <= set(matrix):
        raise ValueError('QUALIFICATION_POPULATION_MISMATCH')
    rules = {'EXEC-%06d' % n: rule for n, rule in RULES.items() if 'EXEC-%06d' % n in results}
    names = sorted({name for rule in rules.values() for name in rule[3:]})
    sources = {LEDGER, REGISTER, 'tools/efx/executors.py', 'tools/efx/qualification.py',
               'tools/efx/p0.py', 'tools/efx/criterion_proposals.py'}
    sources.update(rule[1] for rule in rules.values())
    sources.update(name.rsplit('.', 2)[0].replace('.', '/')+'.py' for name in names)
    from tools.efx.intelligence import OWNERSHIP
    from tools.efx.delivery_matrix import LINKAGE
    sources.update((OWNERSHIP, LINKAGE, REUSE_REPORT, 'tools/efx/official_linkage.py',
                    'tools/efx/delivery_matrix.py', 'validators/validate_registers.py'))
    sources.update(POINTERS)
    pilot_register = 'registers/pilot-registry.v0.2.0.json'
    sources.add(pilot_register)
    sources.update(('tools/efx/auditor.py', 'tools/efx/intelligence.py',
                    'tools/efx/tree_reconciliation.py', 'tools/efx/inventory_sync.py',
                    'validators/inventory_checkpoints.py', 'MAIN-INVENTORY.json'))
    pointers = [repo.json(POINTERS[0])['active_execution_plan'],
                repo.json(POINTERS[1])['checkpoint']['active_execution_plan'],
                repo.json(POINTERS[2])['active_plan_reconciliation']]
    counts = dict(Counter(r['status'] for r in repo.plan['items']))
    reconciled = counters_match(pointers, repo.ledger['version'], counts,
                                repo.plan['remaining'], len(results))
    hashes = {p: check_source(repo, p) for p in sorted(sources)}
    raw = subprocess.check_output([sys.executable, '-B', '-m', 'tools.efx.qualification'],
                                  input=canonical(names), cwd=repo.root, timeout=240)
    passed = json.loads(raw)
    if passed != dict.fromkeys(names, 'PASS'):
        raise ValueError('CASE_SET_MISMATCH')
    if hashes != {p: check_source(repo, p) for p in hashes}:
        raise ValueError('SOURCE_DRIFT')
    inputs = diagnostic_inputs(repo, matrix)
    observations, by_exec, outcomes = [], {}, Counter()
    for eid, item in sorted(matrix.items()):
        record = results.get(eid)
        current = index(item['criteria'], 'id')
        if record is not None and (record['id'] != eid or record['status'] in ('ERROR','HOLD_NO_EXECUTOR')):
            raise ValueError('INVALID_EXECUTOR_RESULT:' + eid)
        checks = index(record['checks'], 'name') if record else {}
        rule = rules.get(eid)
        verified = {cid for cid in ('CHK-07', 'CHK-08')
                    if rule and decision(cid, rule[2], checks, rule[3:], passed)}
        gaps = inspect_execution(inputs, eid, item, head, repo.root, reconciled, verified)
        paths = sorted(inputs.files.get(eid, []))
        qualified = []
        for cid in CRITERIA:
            c = keyed[eid, cid]
            original = current[cid]
            if c['recorded_status'] != original['status'] or (c['recorded_evidence'] or []) != original['evidence']:
                raise ValueError('STALE_CRITERION:' + eid + '/' + cid)
            refs = c['recorded_evidence']
            status = ('FORMALLY_CLOSED' if original['closed'] else
                      'REVIEW_REFERENCE' if refs else 'MISSING_EVIDENCE')
            detail = dict(execution=eid, criterion=cid, recorded=original['status'],
                          requirement=REQUIRED[cid], residual=c['residual'])
            if not original['closed'] and cid == 'CHK-07' and checks:
                detail['observations'] = list(checks.values())
                status = 'DIAGNOSTIC_ONLY' if all(x['ok'] for x in checks.values()) else 'CHECKS_INCOMPLETE'
            if not original['closed'] and cid in verified:
                status = 'SCOPED_VERIFIED'
                qualified.append(cid)
                detail.update(scope=rule[0], implementation=rule[1], cases=list(rule[3:]),
                              required_checks=rule[2] if cid == 'CHK-07' else [],
                              residual=['Confirmar cobertura integral do critério e aceite autorizado.'])
            if (not original['closed'] and cid == 'CHK-11' and rule and reconciled
                    and register_scope_verified(eid, checks, pointers, reconciled)):
                status = 'SCOPED_VERIFIED'
                qualified.append(cid)
                detail.update(scope='Contagem e versão do plano ativo nos três registros',
                              pointers=list(POINTERS), counts=counts, open=len(results),
                              residual=['Verificar os demais campos e a publicação dos registros.'])
            if cid == 'CHK-03':
                detail['artifact_identity'] = [
                    artifact_identity_proof(p, inputs.work.get(p, {}),
                                            inputs.tree.get(p, (None, None))[1], head) for p in paths]
                if not original['closed'] and paths and not gaps[cid] and record is not None:
                    status = 'SCOPED_VERIFIED'
                    qualified.append(cid)
                    detail.update(scope='Identidade Git dos arquivos com dono principal declarado',
                                  residual=['Confirmar a lista integral de entregáveis e o aceite.'])
            route = criterion_route(eid, cid, rule, status, checks)
            if cid == 'CHK-03' and paths and record is not None:
                route.update(mechanism='inspect_execution',
                             validator_ref='tools.efx.qualification:inspect_execution',
                             register_refs=[OWNERSHIP, POINTERS[1]], binding_status='SCOPED_BINDING')
            detail['validation_route'] = route
            detail['reconciliation_candidates'] = reconciliation_candidates(item, cid)
            detail['reconciliation_candidates'].update(historical_review_candidate(eid, cid))
            detail['reconciliation_status'] = reconciliation_status(detail['validation_route'], detail['reconciliation_candidates'])
            structural_refs = detail['validation_route']['structural_check_refs']
            if structural_refs:
                detail['structural_observations'] = [checks[k] for k in structural_refs if k in checks]
                detail['structural_missing'] = [k for k in structural_refs if k not in checks or checks[k].get('observed') is None]
            detail['preflight'] = {
                'validator': 'tools.efx.qualification:inspect_execution',
                'executor': 'tools.efx.p0:run', 'replay': 'tools.efx.p0:verify',
                'status': 'HOLD' if gaps[cid] else 'DIAGNOSTIC_PASS_NOT_ACCEPTANCE',
                'gaps': sorted(set(gaps[cid])), 'formal_closure': False,
            }
            detail['qualification'] = status
            detail['proposed_status'] = ('PARCIAL' if status == 'SCOPED_VERIFIED'
                                         and original['status'] == 'PENDENTE' else original['status'])
            outcomes[status] += 1
            observations.append(detail)
        if qualified:
            by_exec[eid] = qualified
    route_counts = Counter(row['validation_route']['binding_status'] for row in observations)
    family_counts = Counter(row['validation_route']['family'] for row in observations)
    cycle = automation_cycle(inputs, matrix, results, observations,
                             repo.json(pilot_register)['pilots'],
                             repo.json(POINTERS[0]), repo.json(LINKAGE), reconciled, head)
    from tools.efx.counter import expanded_formal_plan
    from validators.validate_registers import validate_evidence_reference
    import re
    def history_available(ref):
        return (isinstance(ref, str) and re.fullmatch(r'[0-9a-f]{7,40}', ref)
                and subprocess.run(['git', 'cat-file', '-e', ref + '^{commit}'], cwd=repo.root,
                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0)
    batch = closure_batch(inputs.population, expanded_formal_plan(repo.ledger, repo.plan),
                          observations, cycle, results,
                          lambda ref: validate_evidence_reference(ref, repo.root), history_available, head)
    return {'automation_cycle': cycle, 'closure_batch': batch,
            'validation_coverage': {'population': len(observations),
                                    'preflight': dict(Counter(row['preflight']['status'] for row in observations)),
                                    'bindings': dict(route_counts), 'families': dict(family_counts),
                                    'reconciliation': dict(Counter(row['reconciliation_status'] for row in observations)),
                                    'structural_diagnostics': dict(Counter(row['validation_route']['structural_status'] for row in observations))},
            'source_commit':head, 'run':os.getenv('GITHUB_RUN_ID'), 'attempt':os.getenv('GITHUB_RUN_ATTEMPT'),
            'source_sha256':hashes, 'results_sha256':digest(canonical(results)),
            'projection_sha256':digest(canonical(projection)), 'cases':passed, 'qualified':by_exec,
            'counts':dict(outcomes), 'criteria':observations, 'formal_closure':False,
            'canonical_writeback':False, 'publication_authorized':False}


if __name__ == '__main__':
    print(json.dumps(focused_cases(json.load(sys.stdin))))
