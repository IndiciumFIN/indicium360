"""Regression for the pending census. Tests only; no operational action."""
import copy
import subprocess
import unittest
from pathlib import Path
from pending_inventory import (ACTIVITIES, HANDOFF, LEDGER, MASTER, NORMS, PILOTS, PLAN,
                               RECONCILIATION, WORK, enumerate_pending, read_snapshot)
from program_run import ABSORPTION, ROOT, rows_by_id
from validators.register_versions import latest
from validators.validate_registers import pilot_relationship_diagnostics


class PendingInventoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sha = subprocess.check_output(['git', '-C', str(ROOT), 'rev-parse', 'HEAD'],
                                          text=True).strip()
        paths = {name: name for name in (LEDGER, MASTER, WORK, RECONCILIATION, HANDOFF, PLAN)}
        for logical, name in ((ACTIVITIES, 'activity-registry'), (PILOTS, 'pilot-registry'), (NORMS, 'normative-matrix')):
            paths[logical] = latest(ROOT, name).relative_to(ROOT).as_posix()
        cls.data, cls.sources = read_snapshot(ROOT, cls.sha, paths)

    def census(self, data=None, rows=None, proof=None):
        data = self.data if data is None else data
        direct, planned = rows_by_id(data[LEDGER])
        if rows is None:
            rows = [{'branch':'ChuchuBeleza','path':'fixture.txt','commit':self.sha,
                     'blob_sha':'a'*40,'classification':'PRESERVE','reason':'fixture'}]
        if proof is None:
            proof = {'rows':len(rows),'occurrences':len(rows),'complete':True}
        return enumerate_pending(data, direct, planned, {'branches':{'ChuchuBeleza':self.sha}},
                                 rows, proof, {'controls':[]},
                                 pilot_relationship_diagnostics(data[WORK],data[MASTER]),
                                 self.sources, self.sha, ABSORPTION)

    def test_complete_known_source_populations(self):
        c = self.census()
        count = c['counts_by_population']
        direct, planned = rows_by_id(self.data[LEDGER])
        self.assertEqual(count['EXEC'],len(set(direct)|set(planned)))
        self.assertEqual(count['LEGACY_ACTIVITY'],len({x['id'] for x in
                          self.data[MASTER]['activities']+self.data[ACTIVITIES]['activities']}))
        self.assertEqual(count['PILOT_DELIVERABLE'],sum(len(p['documentation']) for p in self.data[MASTER]['pilots']))
        self.assertEqual(count['ARTIFACT_STAGE'],len(self.data[WORK]['stages'])*len(self.data[WORK]['artifacts']))
        self.assertEqual(count['AUT_REQUIREMENT'],120)
        self.assertEqual(count['AUTOMATION_FRONT'],18)
        self.assertEqual(count['TECHNICAL_PENDING'],24)
        self.assertEqual(count['GLOBAL_GATE'],20)
        self.assertEqual(count['MODULE'],12)
        self.assertEqual(count['VERTICAL_DELIVERY'],12)
        self.assertFalse(c['global_completeness_certified'])
        self.assertFalse(c['canonical_writeback'])
        self.assertFalse(c['counts_additive'])
        self.assertEqual(c['record_count'],sum(count.values()))
        self.assertEqual(c,self.census())

    def test_reject_duplicate_occurrence(self):
        row = {'branch':'ChuchuBeleza','path':'fixture.txt','commit':self.sha,
               'blob_sha':'a'*40,'classification':'PRESERVE'}
        with self.assertRaisesRegex(ValueError,'DUPLICATE_SOURCE_RECORD'):
            self.census(rows=[row,row])

    def test_fail_closed_when_proof_incomplete(self):
        c = self.census(proof={'rows':1,'occurrences':2,'complete':False})
        self.assertFalse(c['global_completeness_certified'])
        self.assertTrue(any(x.get('proof_complete') is False for x in c['findings']))

    def test_missing_aut_row_is_not_hidden(self):
        data = dict(self.data)
        data[HANDOFF] = '\n'.join(l for l in data[HANDOFF].splitlines() if not l.startswith('| AUT-01.01 '))
        c = self.census(data)
        self.assertEqual(c['counts_by_population']['AUT_REQUIREMENT'],119)
        self.assertTrue(any(x.get('kind') == 'AUT_REQUIREMENT' for x in c['findings']))

    def test_duplicate_legacy_criteria_refused(self):
        data = dict(self.data)
        data[ACTIVITIES] = copy.deepcopy(data[ACTIVITIES])
        data[ACTIVITIES]['activities'].append(data[ACTIVITIES]['activities'][0])
        with self.assertRaisesRegex(ValueError,'DUPLICATE_OR_EMPTY_SOURCE_KEY'):
            self.census(data)

class IndividualizationTests(unittest.TestCase):
    """Amplified census: per-requirement rows, coordinator separation, explicit gaps."""

    def _fixture(self, root):
        import json
        doc = root / 'docs' / 'planning'
        doc.mkdir(parents=True)
        (doc / 'efx-global-completion-candidate-v0.1.0.md').write_text(
            '| Pacote | Camada | EXECs a reconciliar | Entrega | Peso | Estado |\n'
            '|---|---|---|---|---:|---|\n'
            '| H01.01 | Governanca | 063 | x | 1.00 | NOT_ASSESSED |\n'
            '| H01.02 | Governanca | 076, 063 | x | 1.00 | NOT_ASSESSED |\n', encoding='utf-8')
        (root / 'registers' / 'execution').mkdir(parents=True)
        matrix = {'executions': [
            {'id': 'EXEC-000063', 'tests': ['tools/efx/test_a.py']},
            {'id': 'EXEC-000076', 'tests': []}]}
        (root / 'registers' / 'execution' / 'r.e.delivery-matrix.register.json').write_text(
            json.dumps(matrix), encoding='utf-8')
        linkage = {'bindings': [
            {'kind': 'LAYER', 'id': 'H01', 'owner': 'EXEC-000063'},
            {'kind': 'MODULE', 'id': 'M01', 'owner': 'EXEC-000063'},
            {'kind': 'VERTICAL', 'id': 'E01', 'owner': 'EXEC-000063'},
            {'kind': 'PLAN_PACKAGE', 'id': 'H01.01', 'owner': 'EXEC-000063'},
            {'kind': 'PLAN_PACKAGE', 'id': 'H01.02', 'owner': 'EXEC-000076'}]}
        (root / 'registers' / 'execution' / 'r.e.activity-linkage.register.json').write_text(
            json.dumps(linkage), encoding='utf-8')
        master = {'identifier_reconciliation': {'links': {
            'layer': [{'id': 'H01', 'owner': 'EXEC-000063', 'execution_refs': ['EXEC-000063', 'EXEC-000076']}],
            'module': [{'id': 'M01', 'owner': 'EXEC-000063', 'execution_refs': ['EXEC-000063']}],
            'vertical': [{'id': 'E01', 'owner': 'EXEC-000063', 'execution_refs': ['EXEC-000063']}],
            'group': [{'id': 'LEGACY-001-002', 'owner': 'EXEC-000048', 'execution_refs': ['EXEC-000048']}]}},
            'pilots': []}
        return master

    def test_requirements_enumerated_with_coordinator_separation(self):
        import tempfile
        from tools.efx.individualization import census
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            known = {'EXEC-000048', 'EXEC-000063', 'EXEC-000076'}
            row = census(root, self._fixture(root), known, 2)
            self.assertEqual(row['counts']['requirements'], 5)
            packages = {item['id']: item for item in row['requirement_rows'] if item['structure'] == 'PACKAGE'}
            self.assertEqual(packages['H01.02']['coordinator'], 'EXEC-000063')
            self.assertEqual(packages['H01.02']['executors'], ['EXEC-000076'])
            self.assertEqual(packages['H01.02']['bind_status'], 'CANDIDATE')
            self.assertEqual(row['assessment']['unbound'], 0)
            self.assertTrue(row['assessment']['measurable'])
            self.assertIsNone(row['progress'])
            self.assertEqual(row['owner_scope_mismatch'], [])

    def test_association_not_dependency_and_tests_gap(self):
        import tempfile
        from tools.efx.individualization import census
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            known = {'EXEC-000001', 'EXEC-000002', 'EXEC-000048', 'EXEC-000063', 'EXEC-000076'}
            row = census(root, self._fixture(root), known, 2)
            self.assertTrue(row['layers'])
            for item in row['layers']:
                self.assertNotIn('dependencies', item)
                self.assertEqual(item['associated_executions'], item['execution_refs'])
            by_id = {item['id']: item for item in row['requirement_rows']}
            self.assertEqual(by_id['H01']['tests'], ['tools/efx/test_a.py'])
            self.assertIsNone(by_id['H01']['test_gap'])
            self.assertIsNone(by_id['H01.02']['test_gap'])
            self.assertTrue(all('test_gap' in item for item in row['requirement_rows']))
            self.assertEqual(row['vertical_scope_mismatch'], [])
            self.assertTrue(all('individualization' in item for item in row['member_rows']))
            self.assertEqual(row['assessment']['members_with_individual_binding'], 2)

    def test_requirement_execution_and_layer_progress(self):
        import tempfile
        from tools.efx.individualization import census, requirement_execution
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            known = {'EXEC-000048', 'EXEC-000063', 'EXEC-000076'}
            row = census(root, self._fixture(root), known, 2)
            execution = requirement_execution(row['requirement_rows'])
            totals = execution['progress']['totals']
            self.assertEqual(totals['requirements'], 5)
            self.assertEqual(totals['unbound'], 0)
            self.assertEqual(totals['executable_pass'] + totals['executable_hold'], 5)
            self.assertTrue(all(item['status'] in ('EXECUTABLE_PASS', 'EXECUTABLE_HOLD')
                                and not item['creates_execution'] and not item['certified']
                                for item in execution['rows']))
            self.assertEqual(len(execution['progress']['by_structure']), 3)
            self.assertEqual(len(execution['progress']['packages_by_layer']), 1)
            self.assertTrue(all('requirements' in item
                                for item in execution['progress']['packages_by_layer'].values()))
            self.assertFalse(execution['canonical_writeback'])
            self.assertFalse(execution['formal_closure'])
