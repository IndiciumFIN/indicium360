import copy
import json
from collections import Counter
import unittest
from pathlib import Path

from tools.efx import delivery_matrix as dm
from tools.efx_layer_auditor import LayerAuditor, _criteria_population

ROOT = Path(__file__).resolve().parents[2]


def exec_ref(number):
    return f'EXEC-{number:06d}'


class DeliveryMatrixTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.matrix = dm.build(ROOT)
        cls.layer_audit = LayerAuditor(repo_root=ROOT).compute_coverage()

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

    def test_subactivities_artifacts_and_requirements_are_consolidated(self):
        rows = self.matrix['executions']
        subs = [s for r in rows for s in r['subactivities']]
        self.assertEqual(len(subs), len({s['id'] for s in subs}))
        self.assertEqual(sum(bool(s['proposal']) for s in subs), 9)
        self.assertTrue(all(s['proposal']['decision'] is None for s in subs if s['proposal']))
        paths = [p for r in rows for p in r['owned_artifacts']]
        self.assertEqual(len(paths), len(set(paths)))
        listed = [q['id'] for r in rows for q in r['requirements']] + self.matrix['unassigned_requirements']
        self.assertEqual(len(listed), len(set(listed)))
        self.assertEqual(len(listed), 87)

    def test_open_work_outside_the_executions_is_listed(self):
        rows = self.matrix['other_open_activities']
        count = {}
        for row in rows:
            count[row['kind']] = count.get(row['kind'], 0) + 1
        self.assertEqual(len({(r['kind'], r['id']) for r in rows}), len(rows))
        self.assertEqual((count['HANDOFF_PENDING'], count['GLOBAL_GATE']), (24, 20))
        self.assertTrue(all(r['text'] for r in rows), [r['id'] for r in rows if not r['text']][:5])

    def test_activity_and_subactivity_chk_links_are_proposed_with_status(self):
        executions = {row['id']: row for row in self.matrix['executions']}
        items = list(self.matrix['other_open_activities'])
        items.extend(sub for row in executions.values() for sub in row['subactivities'])
        linkage = self.matrix['activity_criterion_linkage']
        # Reconcile source identities, not a frozen population count.
        ledger = json.loads((ROOT / dm.LEDGER).read_text(encoding='utf-8'))
        population = dm._population(ledger)
        expected = []
        for record in population.values():
            for sub in record.get('subactivities') or []:
                expected.append((record['id'], sub['id'], None, sub.get('status'), sub.get('activity')))
                for task in sub.get('remaining_activities') or []:
                    expected.append((record['id'], task['id'], sub['id'], task.get('status'), task.get('activity')))
        observed = [(row['id'], sub['id'], sub['parent'], sub['status'], sub['activity'])
                    for row in executions.values() for sub in row['subactivities']]
        self.assertEqual(Counter(observed), Counter(expected))
        self.assertEqual(len(observed), len({(r[0], r[1]) for r in observed}))
        source = json.loads((ROOT / dm.LINKAGE).read_text(encoding='utf-8'))
        owners = {row['id']: row['owner'] for row in source['bindings'] if row.get('owner')}
        expected_other = dm.open_activities(ROOT, owners)
        self.assertEqual(Counter((r['kind'], r['id'], r['owner']) for r in expected_other),
                         Counter((r['kind'], r['id'], r['owner']) for r in self.matrix['other_open_activities']))
        self.assertEqual(len(items), len(expected) + len(expected_other))
        self.assertEqual(linkage['activities'], len(items))
        self.assertEqual(linkage['with_candidate_criteria'], len(items))
        expected_holds = sum(not r.get('owner') or r['owner'] not in executions for r in expected_other)
        self.assertEqual(linkage['hold_no_owner'], expected_holds)
        self.assertEqual(linkage['proposed_review'], len(items) - expected_holds)
        self.assertEqual(Counter(r['chk_linkage']['status'] for r in items),
                         Counter({'PROPOSED_REVIEW': len(items) - expected_holds,
                                  'HOLD_NO_OWNER': expected_holds}))
        self.assertEqual(linkage['official_links'], 0)
        for item in items:
            proposal = item['chk_linkage']
            self.assertTrue(proposal['criteria'], item['id'])
            self.assertEqual(proposal['activity_status'], item.get('recorded_state', item.get('status')))
            self.assertFalse(proposal['official'], item['id'])
            self.assertFalse(proposal['certified'], item['id'])
            self.assertFalse(proposal['formal_closure'], item['id'])
            if proposal['status'] == 'HOLD_NO_OWNER':
                self.assertIsNone(proposal['owner_execution'], item['id'])
                continue
            source = executions[proposal['owner_execution']]
            source_statuses = {criterion['id']: criterion['status'] for criterion in source['criteria']}
            for candidate in proposal['criteria']:
                self.assertEqual(candidate['owner_criterion_status'],
                                 source_statuses[candidate['id']], item['id'])
                self.assertFalse(candidate['official'], item['id'])
                self.assertFalse(candidate['formal_closure'], item['id'])

    def test_activity_linkage_matches_every_ledger_criterion_and_gate(self):
        ledger = json.loads((ROOT / dm.LEDGER).read_text(encoding='utf-8'))
        population = dm._population(ledger)
        register = json.loads((ROOT / dm.LINKAGE).read_text(encoding='utf-8'))
        rows = {r['id']: r for r in register['executions']}
        self.assertEqual(len(rows), len(register['executions']))
        self.assertEqual(set(rows), set(population))
        counts = Counter()
        open_by_execution = {}
        for eid, record in population.items():
            source = record['formal_closure_check']['criteria']
            expected = {c['id']: c['status'] for c in source}
            counts.update(expected.values())
            self.assertEqual(rows[eid]['criterion_statuses'], expected, eid)
            instances = rows[eid]['criterion_instances']
            self.assertEqual(len(instances), len(source), eid)
            self.assertEqual({c['source_criterion']: (c['status'], c['evidence_recorded']) for c in instances},
                             {c['id']: (c['status'], bool(c.get('evidence'))) for c in source}, eid)
            open_ids = [c['id'] for c in source
                        if c['status'] not in {'APROVADO', 'NAO_APLICAVEL'} or not c.get('evidence')]
            open_by_execution[eid] = open_ids
            self.assertEqual(rows[eid]['open_criteria'], len(open_ids), eid)
            self.assertFalse(rows[eid]['certified'])
        self.assertEqual(register['counts']['criteria_by_status'],
                         {k: counts[k] for k in ('PENDENTE', 'PARCIAL', 'APROVADO', 'NAO_APLICAVEL')})
        for item in register['bindings'] + register['activities']:
            gate = item.get('gate')
            if gate:
                self.assertEqual(gate['execution'], item['owner'])
                self.assertEqual(gate['open'], open_by_execution[item['owner']], item['id'])
                self.assertFalse(gate['satisfied'])
                self.assertFalse(gate['formal_closure'])

    def test_missing_pilot_contract_proposes_the_contract_chk_without_approval(self):
        pilots = [row for row in self.matrix['other_open_activities']
                  if row['kind'] == 'PILOT_WITHOUT_CONTRACT']
        self.assertEqual(len(pilots), 137)
        for row in pilots:
            candidates = {item['id']: item for item in row['chk_linkage']['criteria']}
            self.assertIn('CHK-06', candidates, row['id'])
            self.assertEqual(candidates['CHK-06']['classification'], 'STANDARD')
            self.assertFalse(candidates['CHK-06']['official'])

    def test_exception_chk_is_only_proposed_for_matching_exception_text(self):
        exception = 'Reconcile inherited obligations and evidence before approval'
        matches, _basis = dm._activity_criterion_matches('SUBACTIVITY', exception, exception)
        self.assertIn('CHK-13', matches)
        unrelated, _basis = dm._activity_criterion_matches(
            'SUBACTIVITY', 'Run dependency tests and update the registry', exception)
        self.assertNotIn('CHK-13', unrelated)

    def test_unlinked_exception_criteria_remain_visible_as_holds(self):
        summary = self.matrix['exception_criteria']
        linked = {
            item['chk_linkage']['owner_execution']
            for item in self.matrix['other_open_activities']
            + [sub for row in self.matrix['executions'] for sub in row['subactivities']]
            if any(candidate['id'] == 'CHK-13'
                   for candidate in item['chk_linkage']['criteria'])
        }
        total = sum(any(criterion['id'] == 'CHK-13' for criterion in row['criteria'])
                    for row in self.matrix['executions'])
        self.assertEqual(summary['instances'], total)
        self.assertEqual(summary['linked_to_activity'], len(linked))
        self.assertEqual(summary['unlinked'], total - len(linked))
        if summary['unlinked']:
            self.assertEqual(summary['status'], 'HOLD_MAPPING')

    def test_register_matches_the_sources(self):
        self.assertEqual((ROOT / dm.REGISTER).read_text(encoding='utf-8'), dm.render(ROOT),
                         'run: python3 -B -m tools.efx.delivery_matrix --write')

    def test_body_states_the_hold_and_escapes_tables(self):
        row = copy.deepcopy(self.matrix['executions'][0])
        row['criteria'][0]['description'] = 'a|b'
        text = dm.body(row, 'abc')
        self.assertIn('não emitido', text)
        self.assertIn('a/b', text)

    def test_layer_auditor_reads_all_1261_criteria(self):
        summary = self.layer_audit['criteria_summary']
        self.assertEqual(summary['expected'], 1261)
        self.assertEqual(summary['total_observed'], 1261)
        self.assertEqual(summary['executions_with_criteria'], 97)
        self.assertEqual(sum(summary['by_status'].values()), 1261)
        self.assertEqual(set(summary['by_status']), {'APROVADO', 'PARCIAL', 'PENDENTE'})
        self.assertGreater(summary['by_status']['APROVADO'], 0)
        self.assertGreater(summary['by_status']['PENDENTE'], 0)
        self.assertEqual(len(self.layer_audit['criteria']), 1261)

    def test_layer_auditor_integrates_both_layer_matrices_and_ownership(self):
        self.assertEqual(self.layer_audit['horizontal_completed'], 16)
        self.assertEqual(self.layer_audit['vertical_completed'], 12)
        self.assertEqual(self.layer_audit['horizontal_certified'], 0)
        self.assertEqual(self.layer_audit['vertical_certified'], 0)
        self.assertEqual(self.layer_audit['execs_linked_to_layers'], 97)
        self.assertEqual(self.layer_audit['orphan_count'], 0)
        expected_h01_execs = ([exec_ref(i) for i in range(1, 46)]
                              + [exec_ref(i) for i in (48, 49, 63, 75, 76)])
        self.assertEqual(
            self.layer_audit['horizontal']['H01']['execs'],
            expected_h01_execs,
        )
        self.assertEqual(self.layer_audit['horizontal']['H01']['owner'], exec_ref(63))
        self.assertIn(exec_ref(46), self.layer_audit['horizontal']['H03']['execs'])
        self.assertIn(exec_ref(72), self.layer_audit['horizontal']['H04']['execs'])
        self.assertEqual(self.layer_audit['horizontal']['H12']['owner'], exec_ref(74))
        self.assertIn(exec_ref(48), self.layer_audit['horizontal']['H12']['execs'])
        self.assertIn(exec_ref(49), self.layer_audit['horizontal']['H12']['execs'])
        self.assertEqual(
            self.layer_audit['vertical']['E01']['execs'],
            ['EXEC-000047', 'EXEC-000064', 'EXEC-000065',
             'EXEC-000071', 'EXEC-000074', 'EXEC-000093'],
        )
        self.assertEqual(
            self.layer_audit['auditor_ownership']['execution_refs'],
            ['EXEC-000064', 'EXEC-000069', 'EXEC-000071', 'EXEC-000073',
             'EXEC-000074', 'EXEC-000075', 'EXEC-000090', 'EXEC-000091',
             'EXEC-000094'],
        )

    def test_layer_auditor_rejects_incomplete_criterion_population(self):
        matrix = copy.deepcopy(self.matrix)
        matrix['executions'][0]['criteria'].pop()
        with self.assertRaisesRegex(ValueError, 'INVALID_CRITERION_POPULATION'):
            _criteria_population(matrix)


if __name__ == '__main__':
    unittest.main()
