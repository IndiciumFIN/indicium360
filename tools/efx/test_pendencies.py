import json
import unittest
from pathlib import Path

from tools.efx.activity_detector import propose
from tools.efx.auditor import review
from tools.efx.branch_disposition import dispositions
from tools.efx.duplicate_classification import classify
from tools.efx.executors import Repo

ROOT = Path(__file__).resolve().parents[2]


class Pendencies(unittest.TestCase):
    def test_detector_does_not_create_executions(self):
        repo = Repo(ROOT)
        known = {row['id'] for row in repo.ledger['entries']} | {row['id'] for row in repo.plan['items']}
        master = json.loads((ROOT / 'planning/p.m.master-plan.plan.json').read_text())
        proposals = propose(master, known)
        self.assertEqual(proposals, [])
        self.assertTrue(all(not row['creates_execution'] for row in propose(master, set())))

    def test_duplicates_are_retained(self):
        rows = classify(Repo(ROOT).tree())
        self.assertTrue(all(row['disposition'] == 'RETAIN' and not row['deletion_authorized'] for row in rows))

    def test_branches_are_not_authorized_for_deletion(self):
        rows = dispositions(Repo(ROOT))
        self.assertTrue(rows)
        self.assertTrue(all(not row['deletion_authorized'] and not row['formal_closure'] for row in rows))
        self.assertIn('ChuchuBeleza', {row['branch'] for row in rows})

    def test_auditor_rejects_false_closure(self):
        result = review([{'name': 'closure', 'ok': True, 'formal_closure': True}, {'name': 'open', 'ok': False}])
        self.assertEqual(result['problems'], ['closure'])
        self.assertFalse(result['formal_closure'])
        self.assertFalse(result['canonical_writeback'])


if __name__ == '__main__':
    unittest.main()
