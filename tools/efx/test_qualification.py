"""EXEC-000074 / EXEC-000075: fail closed on incomplete criterion evidence."""
import unittest
from unittest.mock import Mock
from tools.efx.qualification import decision, index, counters_match, qualify, focused_cases


class QualificationTests(unittest.TestCase):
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
