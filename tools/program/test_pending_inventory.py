"""Regression for the pending census. Tests only; no operational action."""
import copy
import re
import subprocess
import unittest
from pathlib import Path
from pending_inventory import (ACTIVITIES, HANDOFF, LEDGER, MASTER, NORMS, PILOTS, PLAN,
                               RECONCILIATION, WORK, enumerate_pending, read_snapshot)
from program_run import ABSORPTION, ROOT, rows_by_id
from validators.validate_registers import pilot_relationship_diagnostics


def latest_register_at(root, sha, name):
    paths = subprocess.check_output(
        ['git', '-C', str(root), 'ls-tree', '-r', '--name-only', sha, 'registers'],
        text=True).splitlines()
    pattern = re.compile(rf'registers/{re.escape(name)}\.v(\d+)\.(\d+)\.(\d+)\.json')
    candidates = []
    for path in paths:
        match = pattern.fullmatch(path)
        if match:
            candidates.append((tuple(map(int, match.groups())), path))
    if not candidates:
        raise ValueError('REGISTER_NOT_FOUND_AT_SNAPSHOT:' + name)
    return max(candidates)[1]


class PendingInventoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sha = subprocess.check_output(['git', '-C', str(ROOT), 'rev-parse', 'HEAD'],
                                          text=True).strip()
        paths = {name: name for name in (LEDGER, MASTER, WORK, RECONCILIATION, HANDOFF, PLAN)}
        for logical, name in ((ACTIVITIES, 'activity-registry'), (PILOTS, 'pilot-registry'), (NORMS, 'normative-matrix')):
            paths[logical] = latest_register_at(ROOT, cls.sha, name)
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

    def _ready_requirement(self, rid='REQ-1', **changes):
        row = {'id': rid, 'structure': 'PACKAGE', 'layer': 'H01',
               'bind_status': 'CANDIDATE', 'activities': ['ACT-1'], 'activity_gap': None,
               'tests': ['tools/program/test_pending_inventory.py'], 'test_gap': None,
               'scripts': ['tools/efx/individualization.py'], 'script_gap': None,
               'dependencies': []}
        row.update(changes)
        return row

    def _materialize_refs(self, root, rows):
        for row in rows:
            for field in ('tests', 'scripts'):
                for reference in row.get(field) or []:
                    path = root / reference
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_text('# fixture\n', encoding='utf-8')

    def test_requirement_execution_and_layer_progress(self):
        import tempfile
        from tools.efx.individualization import census, requirement_execution, requirement_gate_ready
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            known = {'EXEC-000048', 'EXEC-000063', 'EXEC-000076'}
            row = census(root, self._fixture(root), known, 2)
            self._materialize_refs(root, row['requirement_rows'])
            execution = requirement_execution(row['requirement_rows'], root)
            totals = execution['progress']['totals']
            self.assertEqual(totals['requirements'], 5)
            self.assertEqual(totals['unbound'], 0)
            self.assertEqual(totals['ready_candidate'], 0)
            self.assertEqual(totals['hold'], 5)
            self.assertEqual(totals['dependencies_unassessed'], 5)
            self.assertTrue(all(item['status'] == 'HOLD'
                                and item['functional_execution_status'] == 'NOT_EXECUTED'
                                and not item['creates_execution'] and not item['certified']
                                for item in execution['rows']))
            self.assertFalse(requirement_gate_ready(execution, 5))
            self.assertEqual(len(execution['progress']['by_structure']), 3)
            self.assertEqual(len(execution['progress']['packages_by_layer']), 1)
            package_metrics = next(iter(execution['progress']['packages_by_layer'].values()))
            package_rows = [item for item in row['requirement_rows'] if item['structure'] == 'PACKAGE']
            self.assertEqual(package_metrics['with_tests'], sum(bool(item['tests']) for item in package_rows))
            self.assertEqual(package_metrics['with_scripts'], sum(bool(item['scripts']) for item in package_rows))
            self.assertFalse(execution['canonical_writeback'])
            self.assertFalse(execution['formal_closure'])

    def test_requirement_readiness_fails_closed_on_binding_activity_and_reference_gaps(self):
        from tools.efx.individualization import requirement_execution
        root = Path(__file__).resolve().parents[2]
        cases = [
            (self._ready_requirement(bind_status='HOLD_MAPPING'), 'BINDING_NOT_RESOLVED'),
            (self._ready_requirement(activities=[], activity_gap='NO_ACTIVITY_BOUND'), 'NO_ACTIVITY_BOUND'),
            (self._ready_requirement(tests=[], test_gap='NO_TEST_BOUND'), 'NO_TEST_BOUND'),
            (self._ready_requirement(scripts=[], script_gap='NO_SCRIPT_BOUND'), 'NO_SCRIPT_BOUND'),
        ]
        for row, expected_gap in cases:
            with self.subTest(expected_gap=expected_gap):
                result = requirement_execution([row], root)
                self.assertEqual(result['rows'][0]['status'], 'HOLD')
                self.assertIn(expected_gap, result['rows'][0]['gaps'])
        ready = requirement_execution([self._ready_requirement()], root)['rows'][0]
        self.assertEqual(ready['status'], 'READY_CANDIDATE')
        self.assertEqual(ready['functional_execution_status'], 'NOT_EXECUTED')
        self.assertIsNone(ready['evidence_commit'])

    def test_dependency_graph_requires_explicit_resolved_edges(self):
        from tools.efx.individualization import requirement_execution
        root = Path(__file__).resolve().parents[2]
        missing = self._ready_requirement()
        missing.pop('dependencies')
        result = requirement_execution([missing], root)
        self.assertEqual(result['rows'][0]['dependency_status'], 'UNASSESSED')
        self.assertIn('DEPENDENCIES_UNASSESSED', result['rows'][0]['gaps'])
        unresolved = requirement_execution([self._ready_requirement(dependencies=['MISSING'])], root)
        self.assertIn('UNRESOLVED_DEPENDENCY:MISSING', unresolved['rows'][0]['gaps'])
        cycle = requirement_execution([
            self._ready_requirement('A', dependencies=['B']),
            self._ready_requirement('B', dependencies=['A']),
        ], root)
        self.assertTrue(all(item['status'] == 'HOLD' and 'DEPENDENCY_CYCLE' in item['gaps']
                            for item in cycle['rows']))
        blocked = requirement_execution([
            self._ready_requirement('A', activities=[], activity_gap='NO_ACTIVITY_BOUND'),
            self._ready_requirement('B', dependencies=['A']),
        ], root)
        by_id = {item['id']: item for item in blocked['rows']}
        self.assertEqual(by_id['A']['dependency_wave'], 1)
        self.assertEqual(by_id['B']['dependency_wave'], 2)
        self.assertIn('DEPENDENCY_NOT_READY:A', by_id['B']['gaps'])
        self.assertEqual(by_id['B']['status'], 'HOLD')

    def test_requirement_gate_rejects_all_hold_and_counts_unbound(self):
        from tools.efx.individualization import requirement_execution, requirement_gate_ready
        root = Path(__file__).resolve().parents[2]
        held = [self._ready_requirement(f'REQ-{i:03}', bind_status='HOLD_MAPPING')
                for i in range(87)]
        execution = requirement_execution(held, root)
        self.assertEqual(execution['progress']['totals']['hold'], 87)
        self.assertEqual(execution['progress']['totals']['hold_mapping'], 87)
        self.assertFalse(requirement_gate_ready(execution, 87))
        unbound = requirement_execution([self._ready_requirement('UNBOUND', bind_status='UNBOUND')], root)
        self.assertEqual(unbound['progress']['totals']['unbound'], 1)
        ready = requirement_execution([self._ready_requirement(f'REQ-{i:03}')
                                       for i in range(87)], root)
        self.assertTrue(requirement_gate_ready(ready, 87))
        self.assertTrue(all(item['functional_execution_status'] == 'NOT_EXECUTED'
                            for item in ready['rows']))

    def test_layer_coverage_counters_match_referenced_artifacts(self):
        from tools.efx.individualization import requirement_execution
        root = Path(__file__).resolve().parents[2]
        rows = [
            self._ready_requirement('L1', structure='LAYER', layer='H01'),
            self._ready_requirement('P1', structure='PACKAGE', layer='H01'),
            self._ready_requirement('P2', structure='PACKAGE', layer='H01',
                                    tests=[], test_gap='NO_TEST_BOUND',
                                    scripts=[], script_gap='NO_SCRIPT_BOUND'),
        ]
        progress = requirement_execution(rows, root)['progress']
        self.assertEqual(progress['by_structure']['L1']['with_tests'], 1)
        self.assertEqual(progress['by_structure']['L1']['with_scripts'], 1)
        self.assertEqual(progress['by_structure']['L1']['test_coverage'], 1)
        self.assertEqual(progress['by_structure']['L1']['script_coverage'], 1)
        self.assertEqual(progress['packages_by_layer']['H01']['requirements'], 2)
        self.assertEqual(progress['packages_by_layer']['H01']['with_tests'], 1)
        self.assertEqual(progress['packages_by_layer']['H01']['with_scripts'], 1)

    def test_missing_artifact_path_and_missing_root_remain_hold(self):
        import tempfile
        from tools.efx.individualization import requirement_execution
        row = self._ready_requirement(tests=['tests/__efx_missing_fixture__.py'])
        result_without_root = requirement_execution([row])
        self.assertIn('ARTIFACT_PATHS_UNASSESSED', result_without_root['rows'][0]['gaps'])
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            script = root / 'tools/efx/individualization.py'
            script.parent.mkdir(parents=True)
            script.write_text('# fixture\n', encoding='utf-8')
            result = requirement_execution([row], root)
            self.assertEqual(result['rows'][0]['status'], 'HOLD')
            self.assertIn('TEST_ARTIFACT_MISSING:tests/__efx_missing_fixture__.py',
                          result['rows'][0]['gaps'])
            self.assertFalse(result['rows'][0]['artifact_paths_verified'])

    def test_declared_dependencies_reject_unknown_self_and_duplicate(self):
        from tools.efx.individualization import declare_dependencies
        def apply(items):
            return declare_dependencies([{'id': 'a'}, {'id': 'b'}], {'requirements': items})
        rows = apply([{'id': 'b', 'depends_on': ['a']}])
        self.assertEqual(rows[1]['dependencies'], ['a'])
        self.assertNotIn('dependencies', rows[0])
        for items in ([{'id': 'z', 'depends_on': []}], [{'id': 'a', 'depends_on': ['a']}],
                      [{'id': 'a', 'depends_on': ['z']}], [{'id': 'a', 'depends_on': ['b', 'b']}],
                      [{'id': 'a', 'depends_on': []}, {'id': 'a', 'depends_on': []}]):
            with self.assertRaises(ValueError):
                apply(items)

