"""EXEC-000074 / EXEC-000075: fail closed on incomplete criterion evidence."""
import unittest
from unittest.mock import Mock
from tools.efx.qualification import decision, index, counters_match, qualify, focused_cases


class QualificationTests(unittest.TestCase):
    def test_historical_review_candidates_never_approve(self):
        from tools.efx.qualification import historical_review_candidate, criterion_route, reconciliation_status
        for n in range(1, 11):
            cid = 'CHK-%02d' % n
            candidate = historical_review_candidate('EXEC-000001', cid)
            review = candidate['historical_review']
            self.assertEqual(review['review_owner'], 'EXEC-000048')
            self.assertFalse(review['formal_closure'])
            route = criterion_route('EXEC-000001', cid, None, 'MISSING_EVIDENCE')
            self.assertEqual(reconciliation_status(route, candidate),
                             'HUMAN_REQUIRED' if route['mode'] == 'HUMAN_REQUIRED'
                             else 'HOLD_CANDIDATE_REVIEW')
        self.assertEqual(historical_review_candidate('EXEC-000001', 'CHK-11'), {})
        self.assertEqual(historical_review_candidate('EXEC-000002', 'CHK-01'), {})

    def test_scope_rules(self):
        cases = ('positive', 'negative')
        outcomes = dict.fromkeys(cases, 'PASS')
        checks = {'proof': {'ok': True, 'observed': 0}}
        def accepts(cid, tests=cases):
            return decision(cid, ['proof'], checks, tests, outcomes)
        self.assertTrue(accepts('CHK-07'))
        self.assertTrue(accepts('CHK-08'))
        for cid in ('CHK-09', 'CHK-12', 'CHK-13'):
            self.assertFalse(accepts(cid))
        self.assertFalse(accepts('CHK-08', ('positive','positive')))
        self.assertFalse(decision('CHK-07', [], checks, cases, outcomes))
        checks['proof']['observed'] = None
        self.assertFalse(accepts('CHK-07'))
        checks['proof'].update(ok=False, observed='text')
        self.assertFalse(accepts('CHK-07'))
        outcomes['negative'] = 'SKIP'
        self.assertFalse(accepts('CHK-08'))
        with self.assertRaises(ValueError):
            focused_cases(['unittest.nonexistent.test_case'])

    def test_duplicate_and_stale(self):
        with self.assertRaises(ValueError):
            index([{'id':1},{'id':1}], 'id')
        repo = Mock()
        repo.git.return_value = b'new'
        with self.assertRaisesRegex(ValueError, 'COMMIT_MISMATCH'):
            qualify(repo, 'new', {}, {'source_commit':'old'})

    def test_register_mismatch(self):
        counts = {'PARCIAL': 1}
        pointers = [dict(version='v', status_counts=counts, declared_remaining=1,
                         open_by_status=1) for _ in range(3)]
        self.assertTrue(counters_match(pointers, 'v', counts, 1, 1))
        self.assertFalse(counters_match(pointers, 'v', counts, 2, 1))
        self.assertFalse(counters_match(pointers[:2], 'v', counts, 1, 1))
        pointers[2]['version'] = 'old'
        self.assertFalse(counters_match(pointers, 'v', counts, 1, 1))


    def test_criterion_routes_cover_population_without_approval(self):
        from tools.efx.qualification import CRITERION_ROUTES, criterion_route, RULES
        from tools.efx.delivery_matrix import CRITERIA
        self.assertEqual(set(CRITERION_ROUTES), set(CRITERIA))
        for n in range(1, 98):
            eid = 'EXEC-%06d' % n
            for cid in CRITERIA:
                route = criterion_route(eid, cid, RULES.get(n), 'MISSING_EVIDENCE')
                self.assertFalse(route['formal_closure'])
                self.assertEqual(route['execution_status'], 'HOLD_NOT_VERIFIED')
        self.assertEqual(criterion_route('EXEC-000074', 'CHK-08', RULES[74],
                                        'SCOPED_VERIFIED')['mechanism'], 'decision')
        self.assertEqual(criterion_route('EXEC-000074', 'CHK-13', RULES[74],
                                        'MISSING_EVIDENCE')['binding_status'], 'HOLD_SPECIFIC_BINDING')
        self.assertEqual(criterion_route('EXEC-000073', 'CHK-11', RULES[73],
                                        'MISSING_EVIDENCE')['mechanism'], 'counters_match')
        self.assertEqual(CRITERION_ROUTES['CHK-12'][1], 'HUMAN_REQUIRED')


    def test_explicit_validator_references_are_scope_limited(self):
        from tools.efx.qualification import criterion_route, RULES, POINTERS
        route = criterion_route('EXEC-000074', 'CHK-07', RULES[74], 'MISSING_EVIDENCE')
        self.assertEqual(route['validator_ref'], 'tools.efx.qualification:decision')
        self.assertEqual(route['required_checks'], ['traceability_computed'])
        self.assertEqual(len(route['test_refs']), 2)
        self.assertEqual(route['execution_status'], 'HOLD_NOT_VERIFIED')
        route = criterion_route('EXEC-000073', 'CHK-11', RULES[73], 'MISSING_EVIDENCE')
        self.assertEqual(route['register_refs'], list(POINTERS))
        route = criterion_route('EXEC-000074', 'CHK-13', RULES[74], 'MISSING_EVIDENCE')
        self.assertIsNone(route['validator_ref'])
        self.assertEqual(route['test_refs'], [])
        self.assertEqual(route['approval_policy'], 'AUTHORIZED_REVIEW_REQUIRED')


    def test_structural_reconciliation_never_implies_acceptance(self):
        from tools.efx.qualification import criterion_route, STRUCTURAL_BINDINGS
        self.assertEqual(len(STRUCTURAL_BINDINGS), 11)
        for (number, cid), names in STRUCTURAL_BINDINGS.items():
            eid = 'EXEC-%06d' % number
            checks = {name: {'ok': True, 'observed': 0} for name in names}
            route = criterion_route(eid, cid, None, 'MISSING_EVIDENCE', checks)
            self.assertEqual(route['structural_status'], 'DIAGNOSTIC_PASS_NOT_ACCEPTANCE')
            self.assertEqual(route['execution_status'], 'HOLD_NOT_VERIFIED')
            self.assertFalse(route['formal_closure'])
            checks[names[0]]['ok'] = False
            self.assertEqual(criterion_route(eid, cid, None, 'MISSING_EVIDENCE', checks)
                             ['structural_status'], 'HOLD_CHECK_FAILED')
            del checks[names[0]]
            self.assertEqual(criterion_route(eid, cid, None, 'MISSING_EVIDENCE', checks)
                             ['structural_status'], 'HOLD_MISSING_OBSERVATION')


    def test_register_scope_requires_nonempty_observed_checks(self):
        from tools.efx.qualification import register_scope_verified, REGISTER_CHECKS
        for number, required in REGISTER_CHECKS.items():
            eid = 'EXEC-%06d' % number
            pointers = [{'execution_ids': [eid]} for _ in range(3)]
            checks = {name: {'ok': True, 'observed': 0} for name in required}
            self.assertTrue(register_scope_verified(eid, checks, pointers, True))
            self.assertFalse(register_scope_verified(eid, {}, pointers, True))
            self.assertFalse(register_scope_verified(eid, checks, pointers[:2], True))
            self.assertFalse(register_scope_verified(eid, checks, pointers, False))
            checks[required[0]]['observed'] = None
            self.assertFalse(register_scope_verified(eid, checks, pointers, True))
            checks[required[0]].update(observed=0, ok=False)
            self.assertFalse(register_scope_verified(eid, checks, pointers, True))


    def test_candidate_reconciliation_does_not_infer_validator(self):
        from tools.efx.qualification import criterion_route, reconciliation_candidates, reconciliation_status
        item = {'code': ['example.py'], 'tests': ['test_example.py'], 'ci_steps': []}
        for cid, expected in [('CHK-07', 'HOLD_CANDIDATE_REVIEW'),
                              ('CHK-08', 'HOLD_CANDIDATE_REVIEW'),
                              ('CHK-09', 'HOLD_NO_IDENTIFIED_MECHANISM'),
                              ('CHK-12', 'HUMAN_REQUIRED')]:
            route = criterion_route('EXEC-000001', cid, None, 'MISSING_EVIDENCE')
            self.assertEqual(reconciliation_status(route, reconciliation_candidates(item, cid)), expected)
            self.assertFalse(route['formal_closure'])
            self.assertIsNone(route['validator_ref'])

    def test_dependency_proof_is_transitive(self):
        from tools.efx.qualification import dependency_gaps
        rows = {'a': {'dependencies': ['b']}, 'b': {'dependencies': ['c']}, 'c': {}}
        self.assertEqual(dependency_gaps('a', rows, {'b', 'c'}), [])
        self.assertEqual(dependency_gaps('a', rows, {'b'}), ['OPEN:c'])
        rows['c']['dependencies'] = ['a', 'missing']
        self.assertEqual(dependency_gaps('a', rows, {'b', 'c'}), ['CYCLE:a', 'UNKNOWN:missing'])

    def test_preflight_scopes_artifacts_and_inheritance(self):
        from pathlib import Path
        from tools.efx.qualification import inspect_execution, CRITERIA
        row = dict(id='a', activity='A', status='open', merged_from=['b'],
                   formal_closure_check={'status': 'open', 'criteria': [dict(id=c) for c in CRITERIA]})
        source = dict(merger={'successor': 'a'}, subactivities=[dict(id='child', status='open')])
        binding = dict(kind='k', id='i', disposition='RECONCILED', official=True)
        artifact = dict(blob_sha='x', stages={'contract_validation': 'PENDING'})
        reuse = dict(path='p', reviewed_blob_sha='x', rationale='reviewed', decision='REUSE')
        inputs = ({'a': row, 'b': source}, set(), {'a': [binding]}, {'a': ['p']},
                  {'p': artifact}, [reuse], {'p': ('100644', 'x')})
        item = dict(linked_items={'k': ['i']}, ci_steps=[], in_active_plan=True, status='open')
        def scan():
            return inspect_execution(inputs, 'a', item, 'head', Path.cwd(), True)
        gaps = scan()
        for cid in ('CHK-02', 'CHK-03', 'CHK-05', 'CHK-11'):
            self.assertEqual(gaps[cid], [])
        self.assertIn('child', gaps['CHK-13'])
        self.assertIn('UNRESOLVED_INHERITANCE:b', gaps['CHK-13'])
        self.assertIn('CONTRACT_UNVERIFIED:p', gaps['CHK-06'])
        binding['official'] = False
        inputs[-1]['p'] = ('100644', 'y')
        invalid = scan()
        for cid in ('CHK-02', 'CHK-03', 'CHK-05', 'CHK-06', 'CHK-09', 'CHK-12'):
            self.assertTrue(invalid[cid])

    def test_preflight_population_and_replay(self):
        from pathlib import Path
        from tools.efx.qualification import diagnostic_inputs, inspect_execution, REGISTER, CRITERIA
        from tools.efx.executors import Repo
        repo = Repo(Path(__file__).resolve().parents[2])
        matrix = index(repo.json(REGISTER)['executions'], 'id')
        inputs = diagnostic_inputs(repo, matrix)
        head = repo.git('rev-parse', 'HEAD').decode().strip()
        def run():
            return {eid: inspect_execution(inputs, eid, item, head, repo.root, True)
                    for eid, item in matrix.items()}
        result = run()
        self.assertEqual(result, run())
        self.assertEqual(sum(map(len, result.values())), 1261)
        # All owned artifacts must identify their actual Git blob, including
        # the three mutually referential registers via verified snapshots.
        self.assertFalse({eid: gaps['CHK-03'] for eid, gaps in result.items() if gaps['CHK-03']})
        for gaps in result.values():
            self.assertEqual(set(gaps), set(CRITERIA))
            for cid in ('CHK-01', 'CHK-09', 'CHK-10', 'CHK-12'):
                self.assertTrue(gaps[cid])
        matrix.pop(next(iter(matrix)))
        with self.assertRaisesRegex(ValueError, 'INVALID_EXECUTION_POPULATION'):
            diagnostic_inputs(repo, matrix)


class AutomationCycleTests(unittest.TestCase):
    def fixture(self):
        from tools.efx.qualification import CRITERIA, criterion_route
        population = {'a': {'dependencies': []}, 'b': {'dependencies': ['a']}}
        for row in population.values():
            row['formal_closure_check'] = {'criteria': [
                {'id': c, 'status': 'APROVADO' if c == 'CHK-02' else 'PENDENTE'}
                for c in CRITERIA]}
        matrix = {eid: {'criteria': [dict(c, closed=c['status'] == 'APROVADO')
                                      for c in row['formal_closure_check']['criteria']]}
                  for eid, row in population.items()}
        observations = [{'execution': eid, 'criterion': c['id'], 'recorded': c['status'],
                         'preflight': {'gaps': []}, 'validation_route': {'mode': 'AUTOMATED_CANDIDATE'}}
                        for eid, row in matrix.items() for c in row['criteria']]
        inputs = (population, set(), {}, {'a': ['p'], 'b': ['q']},
                  {'p': {'blob_sha': 'blob'}, 'q': {'blob_sha': 'blob'}},
                  [{'path': 'p', 'reviewed_blob_sha': 'blob', 'rationale': 'review', 'decision': 'REUSE'}],
                  {'p': ('100644', 'blob'), 'q': ('100644', 'blob')})
        linkage = {'executions': [{'id': eid, 'criterion_statuses': {c['id']: c['status'] for c in row['criteria']}}
                                  for eid, row in matrix.items()]}
        master = {'identifier_reconciliation': {'links': {'layer': [{'id': 'H', 'execution_refs': ['a', 'b']}]}}}
        return inputs, matrix, {}, observations, [{'id': 'pilot'}], master, linkage, True, 'head'

    def test_candidate_cycle_reconciles_and_never_promotes(self):
        from tools.efx.qualification import automation_cycle
        args = self.fixture()
        report = automation_cycle(*args)
        self.assertEqual(report, automation_cycle(*args))
        self.assertEqual(report['criteria_population'], 26)
        self.assertEqual(report['summary']['artifacts'], 2)
        self.assertEqual(report['summary']['pilot_reference_holds'], 1)
        self.assertEqual(report['dependencies'][0]['dependent_executions'], ['b'])
        self.assertIn('OPEN:a', report['dependencies'][1]['gaps'])
        self.assertEqual(report['artifacts'][0]['identical_blob_candidates'], ['q'])
        self.assertEqual(report['artifacts'][0]['reuse_decision'], 'REUSE')
        self.assertIsNone(report['artifacts'][1]['reuse_decision'])
        self.assertEqual(report['groups'][0]['recorded_approved'], 2)
        self.assertEqual(report['register_reconciliation']['status'], 'DIAGNOSTIC_PASS_NOT_ACCEPTANCE')
        self.assertTrue(all(not r['formal_closure'] for r in report['queue']))
        self.assertTrue(any('REVIEW_ACTIVITY_INDIVIDUALIZATION' in r['gaps'] for r in report['queue']))
        self.assertFalse(report['canonical_writeback'])
        self.assertFalse(report['publication_authorized'])

    def test_candidate_cycle_detects_missing_and_stale_sources(self):
        from tools.efx.qualification import automation_cycle
        args = list(self.fixture())
        args[6]['executions'][0]['criterion_statuses']['CHK-02'] = 'PENDENTE'
        report = automation_cycle(*args)
        self.assertEqual(report['register_reconciliation']['status'], 'HOLD')
        self.assertIn('LINKAGE_CRITERION_MISMATCH:a', report['register_reconciliation']['gaps'])
        args[3].pop()
        with self.assertRaisesRegex(ValueError, 'AUTOMATION_POPULATION_MISMATCH'):
            automation_cycle(*args)


    def test_remediation_exhaustive_and_approval_separated(self):
        from tools.efx.qualification import automation_cycle
        report = automation_cycle(*self.fixture())
        plan = report['remediation_plan']
        self.assertEqual(plan['targeted'], len(report['queue']))
        self.assertEqual(plan['unrouted'], 0)
        self.assertEqual(len(set(t['id'] for t in plan['tickets'])), len(report['queue']))
        for t in plan['tickets']:
            self.assertFalse(t['commit_ready'])
            self.assertFalse(t['formal_closure'])
            self.assertTrue(t['deliverable'])
        by_id = {t['id']: t for t in plan['tickets']}
        self.assertEqual(by_id['a/CHK-04']['approval_required'], ['OWNER_NO_DEPENDENCY'])
        self.assertEqual(by_id['b/CHK-04']['dependency_refs'], ['a'])
        self.assertEqual(by_id['b/CHK-04']['approval_required'], [])
        self.assertEqual(by_id['a/CHK-12']['approval_required'], ['INDEPENDENT_REVIEWER'])
        self.assertEqual(by_id['b/CHK-05']['reuse_review_paths'], ['q'])
        self.assertEqual(by_id['a/CHK-09']['next_gate'], 'AUTHENTICATED_CI')

    def test_evidence_change_impacts_detects_edits_and_removal(self):
        from tools.efx.qualification import evidence_change_impacts
        population = {'a': {'formal_closure_check': {'criteria': [
            {'id': 'CHK-03', 'status': 'APROVADO', 'evidence': ['file:p#sha256:' + 'a'*64]},
            {'id': 'CHK-07', 'status': 'PARCIAL', 'evidence': ['file:q#sha256:' + 'b'*64]}]}}}
        self.assertEqual(evidence_change_impacts(population, {'p': 'a'*64}), [])
        rows = evidence_change_impacts(population, {'p': 'c'*64, 'q': None})
        self.assertEqual([r['path'] for r in rows], ['p', 'q'])
        self.assertTrue(all(r['status'] == 'HOLD_EVIDENCE_REQUALIFICATION' for r in rows))


class ClosureBatchTests(unittest.TestCase):
    def fixture(self):
        from tools.efx.qualification import closure_batch
        pop = {
            'a': {'commit': 'historic', 'formal_closure_check': {'criteria': [
                {'id': 'CHK-01', 'status': 'APROVADO', 'evidence': ['file:p#sha256:h']}]}},
            'b': {'merger': {'successor': 'c'}, 'formal_closure_check': {'criteria': [
                {'id': 'CHK-13', 'status': 'PENDENTE', 'evidence': []}]}},
            'c': {'merged_from': ['b'], 'formal_closure_check': {'criteria': [
                {'id': 'CHK-08', 'status': 'PENDENTE', 'evidence': []}]}},
        }
        plan = {'items': [{'id': 'a', 'lane': 'HISTORICAL_REVIEW', 'review_refs': ['c']},
                          {'id': 'b', 'lane': 'MERGED_REVIEW', 'review_refs': ['c']},
                          {'id': 'c', 'lane': 'EXECUTION_QUEUE', 'review_refs': []}]}
        observations = [
            {'execution': 'a', 'criterion': 'CHK-01', 'recorded': 'APROVADO', 'qualification': 'FORMALLY_CLOSED'},
            {'execution': 'b', 'criterion': 'CHK-13', 'recorded': 'PENDENTE', 'qualification': 'MISSING_EVIDENCE'},
            {'execution': 'c', 'criterion': 'CHK-08', 'recorded': 'PENDENTE', 'qualification': 'SCOPED_VERIFIED',
             'scope': 'positive and negative case', 'residual': ['independent review'], 'cases': ['test']},
        ]
        ticket = {'execution': 'b', 'criterion': 'CHK-13', 'id': 'b/CHK-13',
                  'approval_required': ['OWNER_ACCEPTANCE'], 'deliverable': 'Review', 'gaps': ['HOLD']}
        cycle = {'queue': [ticket], 'remediation_plan': {'tickets': [ticket]}}
        results = {'c': {'status': 'HOLD_CHECKS', 'checks': [{'name': 'gate', 'observed': False, 'ok': False}]}}
        return [pop, plan, observations, cycle, results, lambda r: True, lambda r: r == 'historic', 'head']

    def test_closure_batch_lanes_and_scoped_proposals(self):
        from tools.efx.qualification import closure_batch
        args = self.fixture()
        batch = closure_batch(*args)
        self.assertEqual(batch, closure_batch(*args))
        self.assertEqual(batch['summary']['executions'], 3)
        self.assertEqual(batch['summary']['criteria'], 3)
        self.assertEqual(batch['summary']['merged_reciprocal'], 1)
        self.assertEqual(batch['summary']['historical_commits_available'], 1)
        self.assertEqual(batch['summary']['new_partial_proposals'], 1)
        self.assertEqual(batch['summary']['failed_checks'], 1)
        self.assertEqual(batch['proposals'][0]['proposed'], 'PARCIAL')
        self.assertEqual(batch['approval_requests'][0]['decision'], 'PENDING')
        self.assertFalse(batch['canonical_writeback'])
        self.assertFalse(batch['publication_authorized'])
        self.assertTrue(all(not r['formal_closure'] for r in batch['dossiers']))

    def test_closure_batch_rejects_wrong_inheritance_and_stale_status(self):
        from tools.efx.qualification import closure_batch
        args = self.fixture()
        args[0]['c']['merged_from'] = []
        with self.assertRaisesRegex(ValueError, 'CLOSURE_BATCH_INHERITANCE_MISMATCH'):
            closure_batch(*args)
        args = self.fixture()
        args[2][0]['recorded'] = 'PENDENTE'
        with self.assertRaisesRegex(ValueError, 'CLOSURE_BATCH_STALE_CRITERION'):
            closure_batch(*args)

    def test_closure_batch_rejects_evidence_drift_and_missing_ticket(self):
        from tools.efx.qualification import closure_batch
        args = self.fixture()
        args[5] = lambda r: False
        with self.assertRaisesRegex(ValueError, 'CLOSURE_BATCH_EVIDENCE_DRIFT'):
            closure_batch(*args)
        args = self.fixture()
        args[3]['remediation_plan']['tickets'] = []
        with self.assertRaisesRegex(ValueError, 'CLOSURE_BATCH_CRITERION_MISMATCH'):
            closure_batch(*args)


class MutualArtifactIdentityTests(unittest.TestCase):
    def test_snapshots_require_current_and_recorded_git_identity(self):
        from tools.efx.qualification import artifact_identity_proof
        path = 'MAIN-INVENTORY.json'
        proof = {'method': 'VERIFIED_MUTUAL_SNAPSHOT', 'head': 'head',
                 'snapshot_commit': 'source', 'snapshot_tree': 'tree',
                 'registered_blob': 'old', 'current_blob': 'new',
                 'tree_audit': 'PASS', 'inventory_fingerprints': 'PASS'}
        record = {'blob_sha': 'old', '_mutual_snapshot_proof': proof}
        result = artifact_identity_proof(path, record, 'new', 'head')
        self.assertTrue(result['identity_matches'])
        self.assertEqual(result['registered_blob'], 'old')
        self.assertEqual(result['method'], 'VERIFIED_MUTUAL_SNAPSHOT')
        for actual_path, actual_blob, actual_head in (
                ('unrelated.json', 'new', 'head'), (path, 'different', 'head'),
                (path, 'new', 'different'), (path, None, 'head')):
            self.assertFalse(artifact_identity_proof(actual_path, record, actual_blob, actual_head)['identity_matches'])
        for key in ('tree_audit', 'inventory_fingerprints'):
            invalid = dict(record, _mutual_snapshot_proof=dict(proof, **{key: 'FAIL'}))
            self.assertFalse(artifact_identity_proof(path, invalid, 'new', 'head')['identity_matches'])
        self.assertFalse(artifact_identity_proof(path, {'blob_sha': 'old'}, 'new', 'head')['identity_matches'])
        self.assertEqual(artifact_identity_proof('ordinary', {'blob_sha': 'new'}, 'new', 'head')['method'],
                         'DIRECT_GIT_BLOB')
