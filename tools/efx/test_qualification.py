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
        for gaps in result.values():
            self.assertEqual(set(gaps), set(CRITERIA))
            for cid in ('CHK-01', 'CHK-09', 'CHK-10', 'CHK-12'):
                self.assertTrue(gaps[cid])
        matrix.pop(next(iter(matrix)))
        with self.assertRaisesRegex(ValueError, 'INVALID_EXECUTION_POPULATION'):
            diagnostic_inputs(repo, matrix)
