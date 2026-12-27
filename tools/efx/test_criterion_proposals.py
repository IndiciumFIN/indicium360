import unittest

from tools.efx import criterion_proposals as cp

HEAD = 'a' * 40


def ci_criteria(items):
    return [i for i in items if i['criterion'] in ('CHK-07', 'CHK-08', 'CHK-09')]


def row(checks=(), tests=(), status='PENDENTE'):
    return {'id': 'EXEC-000999', 'current': {c: status for c in cp.CRITERIA},
            'checks': list(checks), 'tests': list(tests)}


GOOD_CHECK = {'name': 'x', 'ok': True, 'observed': 1}
GOOD_TEST = {'path': 'tools/x/test_x.py', 'blob': 'b', 'tests': 2, 'passed': True, 'in_ci': True}
CI = {'run_id': 1, 'head_sha': HEAD, 'conclusion': 'success'}


class CriterionProposalTests(unittest.TestCase):
    def test_no_evidence_stays_pending(self):
        for item in cp.build(HEAD, [row()], CI):
            self.assertEqual((item['proposed_status'], item['evidence']), ('PENDENTE', []))

    def test_full_evidence_never_exceeds_partial(self):
        items = ci_criteria(cp.build(HEAD, [row([GOOD_CHECK], [GOOD_TEST])], CI))
        self.assertEqual({i['proposed_status'] for i in items}, {'PARCIAL'})
        self.assertFalse(any(i['formal_closure'] for i in items))

    def test_failed_check_and_failed_test_are_not_evidence(self):
        items = ci_criteria(cp.build(HEAD, [row([{**GOOD_CHECK, 'ok': False}], [{**GOOD_TEST, 'passed': False}])], CI))
        self.assertEqual([i['evidence'] for i in items], [[], [], []])

    def test_ci_must_match_commit_and_succeed(self):
        with self.assertRaisesRegex(ValueError, 'CI_COMMIT_MISMATCH'):
            cp.build(HEAD, [row()], {**CI, 'head_sha': 'c' * 40})
        with self.assertRaisesRegex(ValueError, 'CI_NOT_SUCCESSFUL'):
            cp.build(HEAD, [row()], {**CI, 'conclusion': 'failure'})

    def test_test_outside_ci_gives_no_ci_evidence(self):
        items = ci_criteria(cp.build(HEAD, [row([GOOD_CHECK], [{**GOOD_TEST, 'in_ci': False}])], CI))
        self.assertEqual([bool(i['evidence']) for i in items], [True, True, False])

    def test_suites_read_from_workflow(self):
        text = 'run: python3 -m unittest discover -s tools/efx -p x' + chr(10) + 'for suite in tools/m02 tests; do'
        self.assertEqual(cp.ci_suites(text), {'tools/efx', 'tools/m02', 'tests'})

    def test_declared_facts_never_cover_human_criteria(self):
        record = {'scope': 's', 'dependencies': ['EXEC-000001'],
                  'implementation_checkpoint': {'commit': 'f' * 40}}
        facts = cp.declared(record, lambda commit: False, [], set())
        items = {i['criterion']: i for i in cp.build(HEAD, [{**row(), 'declared': facts}], CI)}
        self.assertEqual(len(items), 13)
        self.assertEqual(items['CHK-01']['proposed_status'], 'PARCIAL')
        for criterion in ('CHK-03', 'CHK-04', 'CHK-11', 'CHK-12', 'CHK-13'):
            self.assertEqual(items[criterion]['evidence'], [], criterion)

    def test_approved_criteria_are_left_alone(self):
        self.assertEqual(cp.build(HEAD, [row(status='APROVADO')], CI), [])

    def test_project_evidence_includes_historical_and_merged(self):
        def record(eid, status):
            return {'id': eid, 'status': status, 'formal_closure_check': {'criteria': [
                {'id': c, 'status': 'PENDENTE', 'description': 'criterion'} for c in cp.CRITERIA]}}
        a, b, c = (record('EXEC-00000%d' % i, s) for i, s in
                   [(1, 'CONCLUIDO'), (2, 'MERGED'), (3, 'PENDENTE')])
        report = cp.project_evidence({'entries': [a]}, {'items': [b, c]}, HEAD,
                                     {c['id']: {'checks': [GOOD_CHECK]}})
        self.assertEqual(report['criteria_count'], 39)
        self.assertEqual(report['executions'], 3)
        self.assertEqual(report['with_new_observations'], 1)
        self.assertEqual(sum(r['proposed_status'] == 'PARCIAL' for r in report['criteria']), 1)
        self.assertFalse(report['formal_closure'])


if __name__ == '__main__':
    unittest.main()
