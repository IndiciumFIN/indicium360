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

    def test_individualization_enumerates_without_certifying(self):
        from tools.efx.individualization import census, expand
        master = json.loads((ROOT / 'planning/p.m.master-plan.plan.json').read_text())
        known = {row['id'] for row in Repo(ROOT).ledger['entries']} | {row['id'] for row in Repo(ROOT).plan['items']}
        row = census(ROOT, master, known)
        self.assertEqual(expand('A01-A18'), ['A%02d' % n for n in range(1, 19)])
        self.assertEqual(len(expand('LEGACY-001-046')), 46)
        self.assertEqual(row['packages'], 47)
        self.assertEqual(row['duplicate_packages'], [])
        self.assertEqual(row['certified'], 0)
        self.assertIsNone(row['progress'])
        self.assertFalse(row['formal_closure'])
        self.assertGreaterEqual(row['pilots'], 1)
        self.assertLessEqual(row['pilots_without_contract'], row['pilots'])
        self.assertLessEqual(row['deliverables_assessed'], row['deliverable_slots'])
        self.assertEqual(row['members']['AUT01-AUT22'], 22)
        self.assertEqual(sum(1 for item in row['member_rows'] if item['group'] == 'AUT01-AUT22'), 22)
        self.assertEqual(len(row['verticals']), 12)
        self.assertEqual({item['id']: item['requirement_slots'] for item in row['verticals'] if item['requirement_slots']}, {'E05': 54, 'E06': 146, 'E07': 146})
        self.assertEqual(row['legacy_named'], 46)
        self.assertTrue(all(not item['creates_execution'] and not item['certified'] for item in row['package_rows']))
        self.assertTrue(all(item['mapped_execution'] for item in row['member_rows'] if item['group'] == 'LEGACY-001-046'))

    def test_superseded_publication_keeps_its_classification(self):
        text = (ROOT / '.github/workflows/efx-m02.yml').read_text()
        self.assertIn("not in ('PUBLISHED', 'NO_CHANGES', 'HOLD_STALE_SOURCE')", text)
        self.assertNotIn("get('publication') != 'PUBLISHED'", text)

    def test_historical_population_is_not_operational(self):
        from tools.efx.historical_scope import LABELS, census
        scope = census(ROOT)
        self.assertEqual(scope['population'], 507)
        self.assertEqual(sum(scope['counts'].values()), 507)
        self.assertEqual(scope['operational_overlap'], 0)
        self.assertEqual(scope['dispensed'], 0)
        self.assertFalse(scope['certified'])
        self.assertFalse(scope['restored'])
        self.assertTrue(set(scope['counts']) <= set(LABELS))
        self.assertGreater(scope['historical_pilots_with_artifacts'], 5)

    def test_official_links_keep_gates_open(self):
        from tools.efx.official_linkage import build
        document = build(ROOT)
        self.assertGreater(document['counts']['official'], 0)
        self.assertEqual(document['counts']['gates_satisfied'], 0)
        self.assertEqual(document['counts']['executions'], 97)
        self.assertEqual(document['counts']['historical_criteria_closed'], 0)
        first, second = document['historical_closure']['001-015'], document['historical_closure']['016-046']
        self.assertEqual((first['criteria'], second['criteria']), (195, 403))
        self.assertFalse(first['formal_closure'] or second['formal_closure'])
        self.assertGreater(document['counts']['discarded'], 0)
        self.assertEqual(document['counts']['reconciled'] + document['counts']['discarded'], document['counts']['bindings'])
        self.assertTrue(all(row['conclusion'] == 'NOT_CERTIFIED' for row in document['executions']))
        self.assertFalse(document['certified'])
        self.assertTrue(all(row['gate'] and not row['gate']['satisfied'] for row in document['activities']))
        self.assertTrue(all(row['owner'] for row in document['bindings']))
        self.assertEqual(document['counts']['deliverables_not_individually_bound'], 5480)

    def test_capabilities_are_not_deleted(self):
        from tools.efx.capability_inventory import census
        found = census(ROOT)
        self.assertGreater(found['functions'], 0)
        self.assertFalse(found['deletion_authorized'])
        self.assertFalse(any(path.startswith('tests/') for path in found['unused_paths']))

    def test_historical_baseline_pair_ignores_the_operational_sync(self):
        from tools.program.program_run import historical_baseline
        inventory, work = historical_baseline()
        recorded = {row['path']: row['sha'] for row in inventory['entries'] if row['type'] == 'blob'}
        self.assertEqual(inventory['commit'], work['source_commit'])
        self.assertEqual(recorded, {row['path']: row['blob_sha'] for row in work['artifacts']})
        self.assertEqual(len(recorded), 507)


if __name__ == '__main__':
    unittest.main()
