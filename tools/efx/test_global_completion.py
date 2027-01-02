import json
import unittest
from pathlib import Path

from tools.efx import global_completion as gc

ROOT = Path(__file__).resolve().parents[2]


def policy(approved):
    return {'version': 't', 'approved': approved,
            'dimensions': [{'id': 'D01'}, {'id': 'D02'}],
            'groups': [{'name': 'a', 'weight': 3, 'dimensions': ['D01']},
                       {'name': 'b', 'weight': 1, 'dimensions': ['D02']}]}


class GlobalCompletionTests(unittest.TestCase):
    def test_no_percentage_without_an_approved_policy(self):
        out = gc.evaluate(policy(False), {'D01': (1, 2), 'D02': (1, 1)})
        self.assertIsNone(out['global_percent'])
        self.assertEqual(out['global_status'], 'HOLD_POLICY_NOT_APPROVED')
        self.assertFalse(out['canonical_writeback'])

    def test_unmeasured_is_not_zero(self):
        out = gc.evaluate(policy(True), {'D01': (1, 2)})
        self.assertEqual(out['global_status'], 'HOLD_UNMEASURED')
        self.assertIsNone(out['dimensions'][1]['ratio'])
        self.assertIsNone(out['dimensions'][1]['done'])

    def test_weighted_by_group(self):
        self.assertEqual(gc.evaluate(policy(True), {'D01': (1, 2), 'D02': (1, 1)})['global_percent'], 62.5)

    def test_merged_and_eligible_are_not_completion(self):
        self.assertEqual(sum(status == 'CONCLUIDO' for status in ('MERGED', 'ELIGIBLE_FOR_REVIEW', 'CONCLUIDO')), 1)

    def test_the_master_policy_lists_twenty_dimensions_and_publishes_no_percentage(self):
        out = gc.report(ROOT)
        master = json.loads((ROOT / gc.MASTER).read_text(encoding='utf-8'))
        by_id = {d['id']: d for d in out['dimensions']}
        self.assertEqual([d['id'] for d in out['dimensions']], ['D%02d' % i for i in range(1, 21)])
        self.assertEqual(sum(g['weight'] for g in out['groups']), 100)
        self.assertEqual(sorted(i for g in out['groups'] for i in g['dimensions']),
                         ['D%02d' % i for i in range(1, 21)])
        self.assertFalse(out['policy_approved'])
        self.assertIsNone(out['global_percent'])
        self.assertEqual(out['global_status'], 'HOLD_POLICY_NOT_APPROVED')
        self.assertEqual(by_id['D01']['rule'], 'STATUS_CONCLUIDO')
        self.assertEqual(by_id['D02']['rule'], 'ACTIVITY_STATUS_CONCLUIDO')
        self.assertEqual(by_id['D18']['rule'], 'CERTIFIED_FLAG')
        self.assertNotEqual(by_id['D01']['rule'], by_id['D18']['rule'])
        self.assertEqual(by_id['D02']['total'], len(master['activities']))
        self.assertEqual(by_id['D02']['done'], sum(a.get('status') == 'CONCLUIDO' for a in master['activities']))
        for key in ('D05', 'D09', 'D13', 'D15', 'D16', 'D17', 'D19', 'D20'):
            self.assertFalse(by_id[key]['measured'])
            self.assertIsNone(by_id[key]['done'])


if __name__ == '__main__':
    unittest.main()
