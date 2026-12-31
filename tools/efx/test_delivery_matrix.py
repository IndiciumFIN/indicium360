import copy
import unittest
from pathlib import Path

from tools.efx import delivery_matrix as dm

ROOT = Path(__file__).resolve().parents[2]


class DeliveryMatrixTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.matrix = dm.build(ROOT)

    def test_every_execution_of_the_active_plan_is_listed_once(self):
        ids = [r['id'] for r in self.matrix['executions']]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(sorted(r['id'] for r in self.matrix['executions'] if r['in_active_plan']),
                         sorted(self.matrix['active_plan']))

    def test_each_execution_carries_the_thirteen_criteria(self):
        for row in self.matrix['executions']:
            self.assertEqual([c['id'] for c in row['criteria']], list(dm.CRITERIA), row['id'])

    def test_no_certificate_while_a_criterion_is_open(self):
        for row in self.matrix['executions']:
            if not all(c['closed'] for c in row['criteria']):
                self.assertEqual(row['certificate'], 'HOLD', row['id'])

    def test_approval_without_verified_evidence_does_not_close(self):
        for evidence in ([], ['missing.py#' + '0' * 64]):
            self.assertFalse(dm._closed({'status': 'APROVADO', 'evidence': evidence}, ROOT))
        self.assertFalse(dm._closed({'status': 'NAO_APLICAVEL', 'justification': ' '}, ROOT))

    def test_open_work_outside_the_executions_is_listed(self):
        rows = self.matrix['other_open_activities']
        count = {}
        for row in rows:
            count[row['kind']] = count.get(row['kind'], 0) + 1
        self.assertEqual(len({(r['kind'], r['id']) for r in rows}), len(rows))
        self.assertEqual((count['HANDOFF_PENDING'], count['GLOBAL_GATE']), (24, 20))
        self.assertTrue(all(r['text'] for r in rows), [r['id'] for r in rows if not r['text']][:5])

    def test_register_matches_the_sources(self):
        self.assertEqual((ROOT / dm.REGISTER).read_text(encoding='utf-8'), dm.render(ROOT),
                         'run: python3 -B -m tools.efx.delivery_matrix --write')

    def test_body_states_the_hold_and_escapes_tables(self):
        row = copy.deepcopy(self.matrix['executions'][0])
        row['criteria'][0]['description'] = 'a|b'
        text = dm.body(row, 'abc')
        self.assertIn('não emitido', text)
        self.assertIn('a/b', text)


if __name__ == '__main__':
    unittest.main()
