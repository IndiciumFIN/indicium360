import unittest
from hold_review import TODO, document, findings, pilot_contracts, requirement_comparison, suggestion


class Tests(unittest.TestCase):
    def test_nothing_is_approved(self):
        d = document('x', 'c', findings())
        self.assertEqual((d['status'], d['approval']), ('HOLD_REVIEW', 'PENDING'))

    def test_contract_invents_nothing(self):
        row = pilot_contracts({'pilots': [{'id': 'P', 'type': 'T'}]}, {'pilots': []})[0]
        self.assertEqual((row['inputs'], row['acceptance'], row['candidate_source_refs']), (TODO, TODO, []))

    def test_comparison_covers_13_and_decides_none(self):
        rows = requirement_comparison({})
        self.assertEqual(len(rows), 13)
        self.assertEqual({r['absorbed'] for r in rows}, {TODO})

    def test_suggestion(self):
        self.assertEqual(suggestion({'classification': 'HOLD', 'path': 'a'}), 'COMPARE_BOTH_VERSIONS')
        self.assertEqual(suggestion({'classification': 'INCORPORATE', 'path': 'tests/a'}), 'INCORPORATE')


if __name__ == '__main__':
    unittest.main()
