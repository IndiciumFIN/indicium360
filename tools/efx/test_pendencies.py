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
        self.assertEqual(len(row['layers']), 16)
        self.assertEqual(len(row['modules']), 12)
        from tools.efx.individualization import exact_bind
        bound = exact_bind(['H01', 'H02'], [{'id': 'one', 'requirement_refs': ['H01']}, {'id': 'two', 'requirement_refs': ['H01']}])
        self.assertEqual([item['status'] for item in bound], ['HOLD_MAPPING', 'HOLD_MAPPING'])
        self.assertEqual(exact_bind(['H01'], [{'id': 'one', 'requirement_refs': ['H01']}])[0]['status'], 'CANDIDATE')
        self.assertTrue(all(not item['certified'] for item in bound))
        self.assertTrue(all(not item['certified'] and item['tests'] == [] for item in row['layers'] + row['modules']))
        self.assertEqual({item['id']: item['requirement_slots'] for item in row['verticals'] if item['requirement_slots']}, {'E05': 54, 'E06': 146, 'E07': 146})
        self.assertEqual(row['legacy_named'], 46)
        self.assertTrue(all(not item['creates_execution'] and not item['certified'] for item in row['package_rows']))
        self.assertTrue(all(item['mapped_execution'] for item in row['member_rows'] if item['group'] == 'LEGACY-001-046'))

    def test_publication_goes_through_a_reviewed_pull_request(self):
        text = (ROOT / '.github/workflows/efx-m02.yml').read_text()
        self.assertNotIn("remote('push'", text)
        self.assertIn("publication='CANDIDATE_READY'", text)
        self.assertIn("proof.get('source_commit') != os.environ['GITHUB_SHA']", text)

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
        self.assertEqual(document['counts']['executions_certified'], 0)
        self.assertFalse(document['historical_closure']['001-015']['formal_closure'])
        self.assertFalse(document['historical_closure']['016-046']['formal_closure'])
        self.assertEqual(document['counts']['historical_criteria_closed'],
                         document['historical_closure']['001-015']['closed_criteria']
                         + document['historical_closure']['016-046']['closed_criteria'])
        self.assertEqual(document['counts']['criteria_total'], 1261)
        statuses = document['counts']['criteria_by_status']
        self.assertEqual(sum(statuses.values()), 1261)
        self.assertEqual(statuses['NAO_APLICAVEL'], 0)
        self.assertGreater(statuses['APROVADO'], 0)
        self.assertEqual(document['counts']['criteria_reusable'], 12)
        self.assertEqual(document['counts']['exception_templates'], 69)
        self.assertEqual(document['counts']['exception_instances'], 97)
        self.assertEqual(document['counts']['reusable_exception_templates'], 1)
        executions = {row['id']: row for row in document['executions']}
        self.assertEqual(set(executions['EXEC-000073']['criterion_statuses']), {
            f'CHK-{n:02d}' for n in range(1, 14)})
        self.assertEqual(executions['EXEC-000073']['criterion_statuses']['CHK-08'], 'PARCIAL')
        self.assertEqual(executions['EXEC-000073']['criterion_statuses']['CHK-11'], 'PARCIAL')
        self.assertEqual(executions['EXEC-000074']['criterion_statuses']['CHK-07'], 'PARCIAL')
        self.assertEqual(executions['EXEC-000074']['criterion_statuses']['CHK-08'], 'PARCIAL')
        self.assertTrue(all(not row['formal_closure'] for row in document['executions']))
        criteria = {row['id']: row for row in document['criterion_reuse']}
        for number in range(1, 13):
            self.assertTrue(criteria[f'CHK-{number:02d}']['definition_reusable'])
            self.assertEqual(criteria[f'CHK-{number:02d}']['classification'], 'STANDARD')
            self.assertEqual(criteria[f'CHK-{number:02d}']['execution_count'], 97)
        self.assertFalse(criteria['CHK-13']['definition_reusable'])
        self.assertEqual(criteria['CHK-13']['classification'], 'EXCEPTION')
        self.assertEqual(criteria['CHK-13']['description_variants'], 69)
        shared_chk13 = [row for row in criteria['CHK-13']['definitions'] if row['reusable']]
        self.assertEqual(len(shared_chk13), 1)
        self.assertEqual(shared_chk13[0]['execution_count'], 29)
        shared_exception = [row for row in document['exception_templates'] if row['reusable']]
        self.assertEqual(len(shared_exception), 1)
        self.assertEqual(shared_exception[0]['id'], shared_chk13[0]['template_id'])
        self.assertEqual(shared_exception[0]['execution_count'], 29)
        self.assertTrue(all(set(f'CHK-{number:02d}' for number in range(1, 13)) <= set(row['criterion_statuses'])
                            for row in document['executions']))
        self.assertTrue(all(sum(item['classification'] == 'EXCEPTION' for item in row['criterion_instances']) == 1
                            for row in document['executions']))
        self.assertTrue(all(item['status'] == row['criterion_statuses']['CHK-13']
                            for row in document['executions']
                            for item in row['criterion_instances'] if item['classification'] == 'EXCEPTION'))
        self.assertEqual(sum(len(row['criterion_instances']) for row in document['executions']), 1261)
        for template in document['exception_templates']:
            for instance in template['instances']:
                exec_row = executions[instance['execution']]
                linked = next(row for row in exec_row['criterion_instances'] if row['id'] == template['id'])
                self.assertEqual(linked['status'], instance['status'])
                self.assertEqual(linked['evidence_recorded'], instance['evidence_recorded'])
        self.assertEqual(sum(row['execution_count'] for row in document['exception_templates']), 97)
        first, second = document['historical_closure']['001-015'], document['historical_closure']['016-046']
        self.assertEqual((first['criteria'], second['criteria']), (195, 403))
        self.assertFalse(first['formal_closure'] or second['formal_closure'])
        self.assertEqual(document['counts']['discarded'], 0)
        self.assertEqual(document['counts']['activities_discarded'], 0)
        self.assertGreater(document['counts']['retained'], 0)
        counts = document['counts']
        self.assertEqual(sum(counts[k] for k in ('reconciled', 'retained', 'hold_mapping')), counts['bindings'])
        self.assertTrue(all(not str(row['disposition']).startswith('DISCARDED')
                            for row in document['bindings'] + document['activities']))
        self.assertTrue(all(row.get('retained_as') for row in document['bindings'] if row['disposition'] == 'RETAINED_DUPLICATE'))
        from tools.efx.counter import mapping_census
        from tools.efx.official_linkage import HANDOFF, MASTER
        repo = Repo(ROOT)
        master = repo.json(MASTER)
        source = (ROOT / HANDOFF).read_text(encoding='utf-8')
        result = mapping_census(repo.ledger, master, document, source)
        self.assertEqual(result['open_executions'], master['active_execution_plan']['open_by_status'])
        self.assertEqual(result['proposal_count'], result['hold_mapping'] + result['review_scope'])
        self.assertEqual(result['handoff_holds'], result['hold_mapping'] + len(result['scope_routed']))
        with self.assertRaisesRegex(ValueError, 'MAPPING_POPULATION_MISMATCH'):
            mapping_census(repo.ledger, master, document, source + '\n| AUT-99.99 | novo | - | - | HOLD_MAPPING |')
        master['mapping_review']['counts']['HOLD_MAPPING'] += 1
        with self.assertRaisesRegex(ValueError, 'STALE_MAPPING_COUNTER'):
            mapping_census(repo.ledger, master, document, source)
        master['mapping_review']['items'].append(master['mapping_review']['items'][0])
        with self.assertRaisesRegex(ValueError, 'INVALID_MAPPING_REVIEW'):
            mapping_census(repo.ledger, master, document, source)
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
