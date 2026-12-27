import copy
import json
import tempfile
import unittest
from pathlib import Path

from tools.efx import checkpoints, counter, executors, p0, registers
from tools.efx.executors import OPEN, Repo

ROOT = Path(__file__).resolve().parents[2]


class Checkpoints(unittest.TestCase):
    graph = {'A': [], 'B': ['A'], 'C': ['B'], 'D': []}

    def test_dependency_change_invalidates_transitively_only(self):
        before = checkpoints.keys('x', self.graph)
        changed = checkpoints.keys('x', {**self.graph, 'A': ['D']})
        self.assertNotEqual(before['C'], changed['C'])
        self.assertEqual(before['D'], changed['D'])

    def test_input_change_invalidates_everything(self):
        a, b = checkpoints.keys('x', self.graph), checkpoints.keys('y', self.graph)
        self.assertTrue(all(a[k] != b[k] for k in a))

    def test_cycle_rejected(self):
        with self.assertRaises(ValueError):
            checkpoints.keys('x', {'A': ['B'], 'B': ['A']})

    def test_replay_and_tamper(self):
        with tempfile.TemporaryDirectory() as temp:
            store = checkpoints.Store(temp)
            store.put('A', 'k', {'status': 'HOLD'})
            self.assertEqual(store.get('A', 'k'), {'status': 'HOLD'})
            self.assertIsNone(store.get('A', 'other'))
            target = Path(temp) / 'A.json'
            target.write_text(target.read_text().replace('HOLD', 'PASS'))
            self.assertIsNone(store.get('A', 'k'))


class Transaction(unittest.TestCase):
    def test_failed_test_operation_changes_nothing(self):
        document = {'remaining': 42}
        with self.assertRaises(ValueError):
            registers.apply(document, [{'op': 'replace', 'path': '/remaining', 'value': 1},
                                       {'op': 'test', 'path': '/remaining', 'value': 42}])
        self.assertEqual(document, {'remaining': 42})

    def test_no_file_written_when_one_proposal_fails(self):
        with tempfile.TemporaryDirectory() as temp:
            for name in ('a.json', 'b.json'):
                (Path(temp) / name).write_text('{"n":1}')
            with self.assertRaises(ValueError):
                registers.write(temp, {'a.json': [{'op': 'replace', 'path': '/n', 'value': 2}],
                                       'b.json': [{'op': 'test', 'path': '/n', 'value': 9}]})
            self.assertEqual((Path(temp) / 'a.json').read_text(), '{"n":1}')


class Controls(unittest.TestCase):
    def test_every_open_execution_has_an_executor(self):
        repo = Repo(ROOT)
        missing = [r['id'] for r in repo.plan['items']
                   if r['status'] in OPEN and r['id'] not in executors.EXECUTORS]
        self.assertEqual(missing, [])

    def test_counter_reconciliation_is_stable_after_patch(self):
        repo = Repo(ROOT)
        found = counter.reconcile(repo)
        plan = copy.deepcopy(repo.plan)
        fixed = registers.apply(plan, found['patch'])
        self.assertEqual(fixed['remaining'], found['current']['open'])

    def test_passing_checks_never_make_unapproved_execution_eligible(self):
        repo = Repo(ROOT)
        results = {r['id']: {'status': 'CHECKS_PASSED_NOT_CLOSED', 'checks': []}
                   for r in repo.plan['items'] if r['status'] in OPEN}
        rows = p0.eligibility(repo, results)
        self.assertFalse([r['id'] for r in rows if r['eligible'] and r['open_criteria']])

    def test_certificate_detects_tampering(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            (folder / 'a.json').write_text('1')
            before = p0.certify(folder)
            (folder / 'a.json').write_text('2')
            self.assertNotEqual(before, p0.certify(folder))


class CounterValidation(unittest.TestCase):
    def test_invalid_active_population(self):
        for items, remaining, error in [
            ([{'status': 'PLANEJADO'}], 1, 'INVALID_EXECUTION_ID'),
            ([{'id': 'A', 'status': 'PLANEJADO'}] * 2, 2, 'DUPLICATE_EXECUTION_ID'),
            ([{'id': 'A', 'status': 'PLANEJADO'}], None, 'INVALID_REMAINING_COUNTER'),
            ([{'id': 'A', 'status': 'PLANEJADO'}], True, 'INVALID_REMAINING_COUNTER'),
            ([{'id': 'A', 'status': 'PLANEJADO'}], -1, 'INVALID_REMAINING_COUNTER'),
        ]:
            with self.subTest(error=error, remaining=remaining):
                ledger = {'entries': [{'completion_plan': {'items': items, 'remaining': remaining}}]}
                with self.assertRaisesRegex(ValueError, error):
                    counter.census(ledger)


class PlanResolution(unittest.TestCase):
    def test_official_selector_and_historical_overlap(self):
        row = {'id': 'A', 'status': 'PLANEJADO'}
        plan = {'items': [row], 'remaining': 1}
        ledger = {'entries': [{'completion_plan': copy.deepcopy(plan)},
                              {'completion_plan': plan}]}
        ref = {'active_plan_selector': 'latest entries[].completion_plan',
               'execution_ids': ['A']}
        self.assertIs(counter.resolve_plan(ledger, ref), plan)
        with self.assertRaisesRegex(ValueError, 'PLAN_REFERENCE_MISMATCH'):
            counter.resolve_plan(ledger, {**ref, 'execution_ids': ['B']})
        ledger['entries'][0]['completion_plan']['items'].append(row)
        with self.assertRaisesRegex(ValueError, 'DUPLICATE_EXECUTION_ID'):
            counter.resolve_plan(ledger, ref)

    def test_unknown_status_rejected(self):
        ledger = {'entries': [{'completion_plan': {
            'items': [{'id': 'A', 'status': 'UNKNOWN'}], 'remaining': 1}}]}
        with self.assertRaisesRegex(ValueError, 'UNKNOWN_EXECUTION_STATUS'):
            counter.census(ledger)


if __name__ == '__main__':
    unittest.main()
