import tempfile, unittest
from pathlib import Path
from program_run import (ABSORPTION, exec_id, m01_requirements, m03_absorption, m05_identity, m08_dossiers,
                         rows_by_id)


class Tests(unittest.TestCase):
    def test_exec082_bind_actual_inputs(self):
        from program_run import isolation_inputs, isolation_audit, LEDGER, WORK, PLAN
        import hashlib
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            m02 = root / 'm02'
            m02.mkdir()
            names = [LEDGER, WORK, PLAN, 'registers/r.r.register-reconciliation.register.json']
            def write(path):
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(path.name.encode())
                return hashlib.sha256(path.read_bytes()).hexdigest()
            bundle = m02 / 'branches.bundle'
            evidence = dict(source_commit='head', execution_refs=['EXEC-000082'],
                            historical_objects=['pinned'], explicit_findings=[],
                            backup_sha256=write(bundle),
                            register_sha256={key: write(root / key) for key in names},
                            dependency_diagnostics=dict(paths=[], unresolved=[], skipped=[],
                                                        transitive_certification=False))
            bound = isolation_inputs(evidence, root, m02)
            self.assertNotIn('backup_path', evidence)
            def run():
                return isolation_audit(bound, {'M10': {'status': 'HOLD'}}, 'head')
            self.assertEqual(run()['remaining'], ['module_reconciliation', 'transitive_certification'])
            (root / PLAN).write_bytes(b'changed')
            self.assertEqual(run()['status'], 'FAIL')
            write(root / PLAN)
            bundle.write_bytes(b'changed')
            self.assertEqual(run()['status'], 'FAIL')
            bundle.unlink()
            with self.assertRaises(ValueError):
                isolation_inputs(evidence, root, m02)
            bundle.symlink_to(root / PLAN)
            with self.assertRaises(ValueError):
                isolation_inputs(evidence, root, m02)
            with self.assertRaisesRegex(ValueError, 'ISOLATION_REGISTER_SCOPE'):
                isolation_inputs(dict(evidence, register_sha256={'foreign':'x'}), root, m02)

    def test_operational_snapshot_uses_pr_base_not_merge_sha(self):
        import json
        from program_run import check_operational_snapshot
        base, merge = 'a' * 40, 'b' * 40
        with tempfile.TemporaryDirectory() as d:
            event = Path(d) / 'event.json'
            event.write_text(json.dumps({'pull_request': {'base': {'ref': 'ChuchuBeleza', 'sha': base}}}))
            env = {'GITHUB_ACTIONS': 'true', 'GITHUB_EVENT_NAME': 'pull_request',
                   'GITHUB_EVENT_PATH': str(event), 'GITHUB_SHA': merge}
            check_operational_snapshot({'ChuchuBeleza': base}, env, merge)
            for branches in ({'ChuchuBeleza': merge}, {'ChuchuBeleza': base, 'main': base}, {}):
                with self.assertRaisesRegex(ValueError, 'OPERATIONAL_SNAPSHOT_MISMATCH'):
                    check_operational_snapshot(branches, env, merge)
        check_operational_snapshot({'ChuchuBeleza': merge}, {}, merge)
        with self.assertRaisesRegex(ValueError, 'OPERATIONAL_SNAPSHOT_MISMATCH'):
            check_operational_snapshot({'ChuchuBeleza': base}, {}, merge)

    def test_candidate_rename_identity(self):
        from program_run import reconcile_candidate_renames
        expected = {'old': 'new'}
        self.assertEqual(reconcile_candidate_renames({'old': 'a'}, {'new': 'a'}, expected),
                         ({'new': 'a'}, expected))
        for before, after in [
            ({'old': 'a'}, {'new': 'b'}),
            ({'old': 'a'}, {}),
            ({'old': 'a'}, {'new': 'a', 'extra': 'a'}),
            ({'old': 'a', 'other': 'a'}, {'new': 'a'}),
            ({'old': 'a', 'new': 'b'}, {'new': 'a'}),
        ]:
            self.assertEqual(reconcile_candidate_renames(before, after, expected), (before, {}))
        self.assertEqual(reconcile_candidate_renames({'old': 'a'}, {'other': 'a'}, expected),
                         ({'old': 'a'}, {}))

    def test_historical_inventory_check(self):
        import copy, subprocess
        from program_run import historical_inventory_check, inventory
        with tempfile.TemporaryDirectory() as tmp:
            def git(*args):
                return subprocess.check_output(['git', '-C', tmp, *args], text=True).strip()
            git('init', '-q')
            git('config', 'user.email', 'test@example.invalid')
            git('config', 'user.name', 'Test')
            (Path(tmp) / 'fixture.txt').write_text('fixture')
            git('add', 'fixture.txt')
            git('commit', '-qm', 'fixture')
            historical = inventory(tmp, git('rev-parse', 'HEAD'))
            work = {'source_commit': historical['commit'], 'artifacts': [
                {'path': row['path'], 'blob_sha': row['sha']}
                for row in historical['entries'] if row['type'] == 'blob']}
            self.assertEqual(historical_inventory_check(tmp, historical, work)['blob_count'], 1)
            for mutation in ('truncated', 'hash', 'duplicate', 'register', 'mutable', 'missing'):
                h, w = copy.deepcopy(historical), copy.deepcopy(work)
                if mutation == 'truncated':
                    h['truncated'] = True
                elif mutation == 'hash':
                    h['entries'][0]['sha'] = '0' * 40
                elif mutation == 'duplicate':
                    h['entries'].append(h['entries'][0])
                elif mutation == 'register':
                    w['artifacts'][0]['blob_sha'] = '0' * 40
                elif mutation == 'mutable':
                    h['commit'] = 'HEAD'
                else:
                    h['commit'] = '0' * 40
                with self.subTest(mutation=mutation), self.assertRaises((ValueError, RuntimeError)):
                    historical_inventory_check(tmp, h, w)

    def test_isolation_audit_never_promotes_incomplete_evidence(self):
        import hashlib
        from program_run import isolation_audit
        head = 'a' * 40
        with tempfile.TemporaryDirectory() as tmp:
            bundle = Path(tmp) / 'backup.bundle'
            bundle.write_bytes(b'bundle')
            registers, paths = {}, {}
            for i in range(4):
                target = Path(tmp) / f'register-{i}'
                target.write_bytes(f'register-{i}'.encode())
                registers[str(i)] = hashlib.sha256(target.read_bytes()).hexdigest()
                paths[str(i)] = str(target)
            evidence = {'source_commit': head, 'explicit_findings': [],
                        'dependency_diagnostics': {'paths': [], 'unresolved': [], 'skipped': [],
                                                   'transitive_certification': False},
                        'historical_objects': {'commit': head},
                        'backup_sha256': hashlib.sha256(b'bundle').hexdigest(),
                        'backup_path': str(bundle),
                        'register_sha256': registers, 'register_paths': paths,
                        'execution_refs': ['EXEC-000067']}
            modules = {'M10': {'status': 'HOLD'}}
            audit = isolation_audit(evidence, modules, head)
            self.assertEqual(audit['status'], 'HOLD')
            self.assertEqual(audit['remaining'], ['module_reconciliation', 'transitive_certification'])
            self.assertFalse(audit['formal_closure'])
            self.assertFalse(audit['canonical_writeback'])
            evidence['dependency_diagnostics']['transitive_certification'] = True
            modules['M10']['status'] = 'PASS_CANDIDATE'
            self.assertEqual(isolation_audit(evidence, modules, head)['status'], 'PASS_CANDIDATE')
            evidence['backup_sha256'] = 'b' * 64
            self.assertEqual(isolation_audit(evidence, modules, head)['status'], 'FAIL')
            evidence['source_commit'] = 'd' * 40
            self.assertEqual(isolation_audit(evidence, modules, head)['status'], 'FAIL')

    def linked(self):
        planned = {}
        for successor, originals in ABSORPTION.items():
            sid = exec_id(successor)
            planned[sid] = {'merged_from': [exec_id(n) for n in originals]}
            for n in originals:
                planned[exec_id(n)] = {'merger': {'successor': sid}}
        return planned

    def test_absorption_links_but_stays_on_hold(self):
        matrix, out = m03_absorption({}, self.linked())
        self.assertEqual((out['evidence']['originals'], out['evidence']['structurally_linked']), (13, 13))
        self.assertEqual(out['status'], 'HOLD')
        self.assertEqual({r['semantic_absorption'] for r in matrix}, {'PENDING_REVIEW'})

    def test_absorption_reports_broken_link(self):
        planned = self.linked()
        planned['EXEC-000063']['merged_from'].remove('EXEC-000051')
        out = m03_absorption({}, planned)[1]
        self.assertEqual(out['evidence']['structurally_linked'], 12)
        self.assertIn('EXEC-000051', out['remaining'][0])

    def test_duplicate_identity_fails(self):
        plan = {'pilots': [{'id': 'a'}, {'id': 'a'}], 'activities': []}
        self.assertEqual(m05_identity(plan)['status'], 'FAIL')

    def test_latest_plan_item_wins(self):
        ledger = {'entries': [{'id': 'A', 'completion_plan': {'items': [{'id': 'B', 'v': 1}]}},
                              {'id': 'C', 'completion_plan': {'items': [{'id': 'B', 'v': 2}]}}]}
        self.assertEqual(rows_by_id(ledger)[1]['B']['v'], 2)

    def test_dossiers_never_close_and_report_gaps(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = m08_dossiers(Path(tmp), {}, {}, '0', 'x')
            self.assertEqual(len(list((Path(tmp) / 'dossiers').glob('*.md'))), 97)
            self.assertEqual(len(out['evidence']['without_any_record']), 97)
            self.assertEqual(out['status'], 'HOLD')

    def test_unpinned_checkpoint_is_listed(self):
        root = Path(__file__).resolve().parents[2]
        ledger = {'entries': [{'id': 'EXEC-999999', 'activity': 'x', 'checkpoint_ref': 'none.json'}]}
        out = m01_requirements(root, ledger)[1]
        self.assertEqual(out['evidence']['pinned'], 0)


    def test_automation_traceability_is_tracked_and_conservative(self):
        import subprocess
        from program_run import automation_traceability
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            def git(*args):
                subprocess.check_call(['git','-C',tmp,*args],stdout=subprocess.DEVNULL)
            git('init','-q')
            git('config','user.email','test@example.invalid')
            git('config','user.name','Test')
            (root/'tracked.md').write_text('AUT-03.01 EXEC-000063 AUT-03.01')
            (root/'untracked.md').write_text('AUT-22')
            git('add','tracked.md')
            git('commit','-qm','fixture')
            result=automation_traceability(root,{'version':'test'})
            self.assertEqual(len(result['groups']),22)
            self.assertEqual(result['references']['AUT-03.01'],['tracked.md'])
            self.assertEqual(result['references']['EXEC-000063'],['tracked.md'])
            self.assertNotIn('AUT-22',result['references'])
            self.assertFalse(any(g['implementation_verified'] for g in result['groups']))
            self.assertFalse(result['canonical_writeback'])

    def test_pending_controls_reuse_existing_execs(self):
        from program_run import POLICY_EXEC, bind_pending_control
        row = bind_pending_control('M05', 'definir a licença (decisão do titular)')
        self.assertTrue(row['control_exists'])
        self.assertFalse(row['created'])
        self.assertEqual(row['executed_by'], 'EXEC-000069')
        self.assertEqual(row['candidate_exec'], 'EXEC-000086')
        self.assertEqual(row['execution_status'], 'HOLD_EXISTING_CONTROL')
        dynamic = bind_pending_control('M01', 'sem checkpoint fixado: ["EXEC-000001"]')
        self.assertEqual(dynamic['candidate_exec'], POLICY_EXEC['execution_registration'])
        gate = bind_pending_control('G10', 'formal closure requires M01 closed, human review and official EXECs')
        self.assertEqual(gate['control'], 'tools/m02/m02_run.py:G10_closure')
        self.assertFalse(gate['formal_closure'])


    def test_capability_reconciliation_matches_tokens_without_certifying(self):
        from program_run import CAPABILITIES, ROOT, automation_inventory, capability_reconciliation
        result = capability_reconciliation(ROOT, automation_inventory(ROOT))
        by_id = {row['id']: row for row in result['rows']}
        self.assertEqual(len(CAPABILITIES), 88)
        self.assertEqual(len(by_id), 88)
        self.assertEqual(by_id['AUT-B01']['status'], 'IMPLEMENTATION_TOKEN')
        self.assertEqual(by_id['AUT-A07']['status'], 'IMPLEMENTATION_TOKEN')
        self.assertEqual(by_id['AUT-C05']['status'], 'IMPLEMENTATION_TOKEN')
        self.assertEqual(by_id['AUT-H09']['status'], 'IMPLEMENTATION_TOKEN')
        self.assertFalse(by_id['AUT-H09']['certified'])
        self.assertTrue(all(not row['functional'] and not row['certified'] and not row['corrective_applied'] for row in result['rows']))
        self.assertFalse(result['formal_closure'])
        self.assertFalse(result['canonical_writeback'])


    def test_evidence_fingerprint_audit(self):
        import json
        from program_run import evidence_fingerprint_audit
        from validators.dependency_fingerprints import fingerprint
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            path=root/'registers/work-status/r.w.artifact-work-status.register.json'
            path.parent.mkdir(parents=True)
            deps={'source':'a'*64}
            stages=['match','missing','manifest','mismatch','invalid']
            row={'path':'a','blob_sha':'b'*40,
                 'stage_fingerprints':{'match':fingerprint('match',deps),
                                       'manifest':'c'*64,'mismatch':'c'*64,'invalid':'c'*64},
                 'stage_dependencies':{'match':deps,'mismatch':deps,'invalid':{'source':'bad'}}}
            path.write_text(json.dumps({'version':'test','stages':stages,'artifacts':[row]}))
            result=evidence_fingerprint_audit(root)
            self.assertEqual(result['counts'],{'MATCH_CANDIDATE':1,'HOLD_MISSING_FINGERPRINT':1,
                'HOLD_MISSING_DEPENDENCY_MANIFEST':1,'HOLD_FINGERPRINT_MISMATCH':1,
                'HOLD_INVALID_DEPENDENCIES':1})
            self.assertFalse(any(r['reuse_authorized'] for r in result['rows']))
            self.assertFalse(result['canonical_writeback'])


if __name__ == '__main__':
    unittest.main()
