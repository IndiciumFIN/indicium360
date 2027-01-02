import json
import unittest
from pathlib import Path

from tools.efx import intelligence

ROOT = Path(__file__).resolve().parents[2]


class FileOwnershipTests(unittest.TestCase):
    """EXEC-000090: a declared owner must name one existing file and one known execution."""

    def test_valid_rows_are_returned(self):
        document = {'files': [{'path': 'a', 'owner': 'OWNER'}]}
        self.assertEqual(intelligence.declared_owners(document, {'a'}, {'OWNER'}), {'a': 'OWNER'})

    def test_unknown_path_unknown_owner_and_second_owner_fail(self):
        row = {'path': 'a', 'owner': 'OWNER'}
        for rows, paths, known in (([row], set(), {'OWNER'}),
                                   ([row], {'a'}, set()),
                                   ([row, dict(row)], {'a'}, {'OWNER'})):
            with self.assertRaises(ValueError):
                intelligence.declared_owners({'files': rows}, paths, known)

    def test_register_matches_the_decisions_in_the_report(self):
        register = json.loads((ROOT / intelligence.OWNERSHIP).read_text(encoding='utf-8'))
        lines = (ROOT / register['source']).read_text(encoding='utf-8-sig').splitlines()[1:]
        decided = {line.split(';')[0]: line.split(';')[-1] for line in lines if line.split(';')[-1]}
        self.assertEqual({r['path']: r['owner'] for r in register['files']}, decided)


if __name__ == '__main__':
    unittest.main()
