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
from collections import Counter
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
    sources.add(OWNERSHIP)
    sources.update(POINTERS)
    sources.update(('tools/efx/auditor.py', 'tools/efx/intelligence.py'))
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
    observations, by_exec, outcomes = [], {}, Counter()
    for eid, item in sorted(matrix.items()):
        record = results.get(eid)
        current = index(item['criteria'], 'id')
        if record is not None and (record['id'] != eid or record['status'] in ('ERROR','HOLD_NO_EXECUTOR')):
            raise ValueError('INVALID_EXECUTOR_RESULT:' + eid)
        checks = index(record['checks'], 'name') if record else {}
        rule = rules.get(eid)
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
            if not original['closed'] and rule and decision(cid, rule[2], checks, rule[3:], passed):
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
            detail['validation_route'] = criterion_route(eid, cid, rule, status, checks)
            detail['reconciliation_candidates'] = reconciliation_candidates(item, cid)
            detail['reconciliation_status'] = reconciliation_status(detail['validation_route'], detail['reconciliation_candidates'])
            structural_refs = detail['validation_route']['structural_check_refs']
            if structural_refs:
                detail['structural_observations'] = [checks[k] for k in structural_refs if k in checks]
                detail['structural_missing'] = [k for k in structural_refs if k not in checks or checks[k].get('observed') is None]
            detail['qualification'] = status
            detail['proposed_status'] = ('PARCIAL' if status == 'SCOPED_VERIFIED'
                                         and original['status'] == 'PENDENTE' else original['status'])
            outcomes[status] += 1
            observations.append(detail)
        if qualified:
            by_exec[eid] = qualified
    route_counts = Counter(row['validation_route']['binding_status'] for row in observations)
    family_counts = Counter(row['validation_route']['family'] for row in observations)
    return {'validation_coverage': {'population': len(observations),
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
