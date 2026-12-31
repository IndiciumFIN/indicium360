import tempfile
import unittest
import os
from pathlib import Path
from unittest.mock import Mock, patch

from tools.efx import __main__ as engine


class EngineTests(unittest.TestCase):
    def test_dynamic_main_references(self):
        for source in ('git checkout main', 'git fetch origin main',
                       'ref: main', 'uses: org/repo@main', 'git diff origin/main'):
            self.assertEqual(engine.dynamic_main_references('fixture', source),
                             [{'path': 'fixture', 'line': 1}])
        for source in ('ref: ChuchuBeleza', '^refs/heads/main',
                       "if 'main' in branches:", '# git checkout main',
                       'ref: f370583a225b0a305b173b7268484c767cb8e85d'):
            self.assertEqual(engine.dynamic_main_references('fixture', source), [])

    def test_isolation_dependency_paths(self):
        graph = {'edges': [['wf', 'a'], ['a', 'b'], ['b', 'a'], ['x', 'y']],
                 'unresolved': [['a', 'missing'], ['x', 'outside']],
                 'skipped': [['b', 'SIZE_LIMIT']], 'coverage': 'STATIC_LITERAL_REFERENCES'}
        result = engine.isolation_dependency_paths(graph, ['wf'], [{'path': 'b'}, {'path': 'y'}])
        self.assertEqual(result['paths'], [['wf', 'a', 'b']])
        self.assertEqual(result['reachable_count'], 3)
        self.assertEqual(result['unresolved'], [['a', 'missing']])
        self.assertEqual(result['skipped'], [['b', 'SIZE_LIMIT']])
        self.assertFalse(result['transitive_certification'])
        self.assertEqual(engine.isolation_dependency_paths(graph, ['wf'], [])['paths'], [])

    def test_layers(self):
        rows = [{'id': k, 'dependencies': list(v)} for k, v in
                [('A', ''), ('B', 'A'), ('C', 'A'), ('D', 'BC')]]
        self.assertEqual(engine.waves(rows), [['A'], ['B', 'C'], ['D']])
        with self.assertRaises(ValueError):
            engine.waves(rows + rows)
        rows[0]['dependencies'] = ['D']
        with self.assertRaises(ValueError):
            engine.waves(rows)

    def test_pinned_branches(self):
        base = dict(target='ChuchuBeleza', target_commit='c')
        report = dict(base, branches={'pilot': 'a', 'test': 'b', 'ChuchuBeleza': 'c'})
        history = dict(base, branch_count=3, comparisons=[
            dict(base, branch=n, source_commit=s, source_only=['shared'])
            for n, s in [('pilot', 'a'), ('test', 'b')]])
        self.assertEqual(engine.branch_summary(report, history, 'c')['distinct_source_commits'], 1)
        report['branches']['main'] = report['branches'].pop('pilot')
        history['comparisons'][0]['branch'] = 'main'
        with self.assertRaises(ValueError):
            engine.branch_summary(report, history, 'c')
        report['branches']['pilot'] = report['branches'].pop('main')
        history['comparisons'][0]['branch'] = 'pilot'
        history['comparisons'][0]['source_commit'] = 'stale'
        with self.assertRaises(ValueError):
            engine.branch_summary(report, history, 'c')
        history['comparisons'].pop()
        with self.assertRaises(ValueError):
            engine.branch_summary(report, history, 'c')

    @patch('tools.efx.__main__.time.sleep')
    def test_selective_retry(self, sleep):
        self.assertEqual(engine.retry_read(Mock(side_effect=[TimeoutError(), 3])), 3)
        reader = Mock(side_effect=TimeoutError)
        with self.assertRaises(TimeoutError):
            engine.retry_read(reader)
        self.assertEqual(reader.call_count, 3)
        reader = Mock(side_effect=ValueError)
        with self.assertRaises(ValueError):
            engine.retry_read(reader)
        self.assertEqual(reader.call_count, 1)

    def test_resume(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            calls = []
            def run(phase):
                calls.append(phase)
                for name in engine.OUTPUTS[phase]:
                    engine.save(root / (name + '.json'), {})
            actions = {p: lambda p=p: run(p) for p in engine.PHASES}
            def resume(sha):
                engine.pipeline(root, {'sha': sha}, actions, 'finalize', True)
            resume('a')
            calls.clear()
            resume('a')
            self.assertFalse(calls)
            (root / 'deterministic-execution-queue.json').write_text('changed')
            resume('a')
            self.assertEqual(calls, list(engine.PHASES[2:]))
            calls.clear()
            resume('b')
            self.assertEqual(calls, list(engine.PHASES))

    def test_failed_phase_never_cached(self):
        with tempfile.TemporaryDirectory() as directory:
            action = Mock(side_effect=ValueError)
            for _ in range(2):
                with self.assertRaises(ValueError):
                    engine.pipeline(Path(directory), {}, {'audit': action}, 'audit', True)
            self.assertEqual(action.call_count, 2)

    def test_workflow_policy_rejects_mutations(self):
        import shutil
        import subprocess
        if not shutil.which('ruby'):
            self.skipTest('Ruby unavailable outside Actions')
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            folder = root / '.github/workflows'
            shutil.copytree('.github/workflows', folder)
            rulesets = root / '.github/rulesets'
            rulesets.mkdir(parents=True)
            for name in ('EFX-RS-005-OPERATIONAL-WRITE-ALLOWED.json',
                         'EFX-RS-006-OPERATIONAL-PROTECTION.json'):
                shutil.copyfile(Path('.github/rulesets') / name, rulesets / name)
            ledger = root / engine.LEDGER
            ledger.parent.mkdir(parents=True)
            shutil.copyfile(engine.LEDGER, ledger)
            def valid(proposal=False):
                import os
                environment = os.environ.copy()
                if proposal:
                    environment.pop("EFX_APPROVAL_TOKEN", None)
                r = subprocess.run(['ruby', str(Path('tools/program/validate_workflows.rb').resolve())],
                                   cwd=root, capture_output=True, timeout=30, env=environment)
                return r.returncode == 0, r.stdout.decode(errors='replace')
            passes, output = valid()
            if not passes and 'EFX APPROVE NAMES ' in output:
                self.skipTest('Workflow manifest awaits its exact owner approval in GitHub Actions')
            self.assertTrue(passes, output)
            for suffix in ('yml', 'yaml'):
                extra = folder / ('forbidden.' + suffix)
                extra.write_text('jobs: {}')
                self.assertFalse(valid()[0])
                extra.unlink()
            entry = folder / 'efx-m02.yml'
            original = entry.read_text()
            for old, new in [('EXEC_000094', 'EXEC_999999'), ('contents: read', 'contents: write'),
                             ('JOB_001_exec_000094_act_010', 'unregistered'),
                             ('WF-01-Central', 'EFX | M02 | Central'),
                             ('WF_01_JOB_001_governance', 'WF_01_JOB_002_governance'),
                             ('EXEC_000094_governance', 'EXC_000094_governance'),
                             ('EXEC_000094_governance', 'EXEC_000094_other'),
                             ('exec_000094_act_020', 'exec_000067_act_020'),
                             ('act_020 - Validate', 'act_021 - Validate'), ('[ChuchuBeleza]', '[other]'),
                             (', WF_01_JOB_004_execution_orchestration]', ']'),
                             (', WF_01_JOB_005_pilot_validation]', ']'),
                             ('--governance','--skip'),
                             ('--check-scope','--skip'),
                             ("outputs.eligible == 'true'", "outputs.eligible == 'false'"),
                             ('timeout-minutes: 10','continue-on-error: true'),
                             ('act_020 - Validate', 'act_020 - Renamed'),
                             ('art_001_evidence_', 'art_009_evidence_'),
                             ('JOB_006_exec_000069_art_001', 'JOB_007_exec_000069_art_001')]:
                with self.subTest(mutation=old):
                    self.assertIn(old, original)
                    entry.write_text(original.replace(old, new, 1))
                    self.assertFalse(valid(proposal=True)[0])
            for old, new in [('act_020', 'act_025'), ('art_001_evidence_', 'art_001_report_'),
                             ('WF_01_JOB_008_', 'WF_01_JOB_018_'),
                             ('transaction', 'transactions')]:
                with self.subTest(consistent_rename=old):
                    self.assertIn(old, original)
                    entry.write_text(original.replace(old, new))
                    self.assertFalse(valid(proposal=True)[0])
            entry.write_text(original)
            legacy = folder / 'efx-p0.yml'
            legacy.write_text(legacy.read_text() + '\n# modified\n')
            self.assertFalse(valid()[0])

    def test_scope_gate_allows_pr_checks_without_authorizing_publication(self):
        import os
        import subprocess
        with tempfile.TemporaryDirectory() as directory:
            root = Path(__file__).resolve().parents[2]
            sha = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=root, text=True).strip()
            output = Path(directory) / 'output'
            summary = Path(directory) / 'summary'
            environment = os.environ.copy()
            environment.update({
                'GITHUB_ACTIONS': 'true',
                'GITHUB_EVENT_NAME': 'pull_request',
                'GITHUB_BASE_REF': 'ChuchuBeleza',
                'GITHUB_HEAD_REF': 'candidate',
                'GITHUB_REF': 'refs/pull/1/merge',
                'GITHUB_SHA': sha,
                'GITHUB_RUN_ID': '1',
                'GITHUB_RUN_ATTEMPT': '1',
                'GITHUB_OUTPUT': str(output),
                'GITHUB_STEP_SUMMARY': str(summary),
            })
            result = subprocess.run(
                ['python3', '-B', '-m', 'tools.efx', '--check-scope'],
                cwd=root, env=environment, capture_output=True, text=True, timeout=60)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn('eligible=true', output.read_text())
            self.assertIn('"publication_authorized": false', result.stdout)

    def test_naming_owner_approval(self):
        import shutil
        import subprocess
        if not shutil.which('ruby'):
            self.skipTest('Ruby unavailable outside Actions')
        source = str(Path('tools/program/validate_workflows.rb').resolve())
        script = """
          digest = 'a' * 64
          author = {'id'=>226369191, 'login'=>'IndiciumFIN', 'type'=>'User'}
          comment = {'id'=>1, 'commit_id'=>OwnerApproval::ANCHOR, 'user'=>author,
                     'body'=>"EFX APPROVE NAMES #{digest}"}
          abort unless OwnerApproval.decision([comment],digest) == 1
          abort if OwnerApproval.decision([comment], 'b' * 64)
          abort if OwnerApproval.decision([comment.merge('user'=>author.merge('id'=>99))], digest)
          abort if OwnerApproval.decision([comment.merge('performed_via_github_app'=>{'id'=>1})], digest)
          abort if OwnerApproval.decision([comment.merge('commit_id'=>'other')], digest)
          abort if OwnerApproval.decision([comment.merge('body'=>'approved')], digest)
          revoke = comment.merge('id'=>2,'body'=>"EFX REVOKE NAMES #{digest}")
          abort if OwnerApproval.decision([revoke,comment], digest)
        """
        subprocess.run(['ruby', '-r', source, '-e', script], check=True, timeout=15)

    def test_protection_diff_distinguishes_omission_and_drift(self):
        expected = dict(name='example', target='branch', enforcement='active', bypass_actors=[],
                        conditions={'ref_name':{'include':['b','a'],'exclude':[]}},
                        rules=[{'type':'update','parameters':{'update_allows_fetch_and_merge':False}}])
        observed = dict(expected,conditions={'ref_name':{'include':['a','b'],'exclude':[]}})
        self.assertEqual(engine.protection_diff(expected, observed), {'drift':[], 'unverified':[]})
        observed['conditions'] = {'ref_name':{'include':['a','b']}}
        self.assertEqual(engine.protection_diff(expected, observed), {'drift':[], 'unverified':[]})
        observed['rules'] = [{'type':'update'}]
        self.assertEqual(engine.protection_diff(expected,observed)['unverified'],['update_allows_fetch_and_merge'])
        observed['rules'][0]['parameters'] = {'update_allows_fetch_and_merge':True}
        observed['enforcement'] = 'disabled'
        observed.pop('bypass_actors')
        result = engine.protection_diff(expected,observed)
        self.assertEqual(result['unverified'],['bypass_actors'])
        self.assertEqual(result['drift'],['enforcement','update_allows_fetch_and_merge'])

    def test_rs004_omission_only_nonfork_no_upstream(self):
        import copy
        expected = dict(name='EFX-RS-004-MAIN-ISOLATION', target='branch',
                        enforcement='active', bypass_actors=[],
                        conditions={'ref_name':{'include':['refs/heads/main'],'exclude':[]}},
                        rules=[{'type':'creation'},
                               {'type':'update','parameters':{'update_allows_fetch_and_merge':False}},
                               {'type':'deletion'},{'type':'non_fast_forward'}])
        observed = copy.deepcopy(expected)
        observed['rules'][1].pop('parameters')
        key = 'update_allows_fetch_and_merge'
        result = engine.protection_diff(expected,observed,repository_fork=False)
        self.assertEqual(result, {'drift':[], 'unverified':[],
                                  'api_readback_limitations':[key+':NOT_RETURNED_NON_FORK_NO_UPSTREAM']})
        for fork in (True,None,0):
            self.assertIn(key, engine.protection_diff(expected,observed,repository_fork=fork)['unverified'])
        for change in ('missing_bypass','bypass','disabled','other_branch','missing_update'):
            modified = copy.deepcopy(observed)
            if change == 'missing_bypass':
                modified.pop('bypass_actors')
            elif change == 'bypass':
                modified['bypass_actors'] = [{'actor_type':'RepositoryRole','actor_id':5}]
            elif change == 'disabled':
                modified['enforcement'] = 'disabled'
            elif change == 'other_branch':
                modified['conditions']['ref_name']['include'] = ['refs/heads/other']
            else:
                modified['rules'].pop(1)
            result = engine.protection_diff(expected,modified,repository_fork=False)
            self.assertNotIn('api_readback_limitations',result)
            self.assertTrue(result['drift'] or result['unverified'])
        observed['rules'][1]['parameters'] = {key:True}
        self.assertIn(key,engine.protection_diff(expected,observed,repository_fork=False)['drift'])
        observed['rules'][1]['parameters'] = {key:0}
        self.assertIn(key,engine.protection_diff(expected,observed,repository_fork=False)['drift'])
        observed['rules'][1]['parameters'] = {key:False}
        self.assertEqual(engine.protection_diff(expected,observed,repository_fork=False),
                         {'drift':[],'unverified':[]})

    def test_policy_preflight_blocks_unverified_rulesets(self):
        from tools.program import program_run
        with tempfile.TemporaryDirectory() as directory:
            report = {
                'syntax_errors': [],
                'open_without_executor': [],
                'criterion_schema_gaps': [],
                'dependency_cycles': [],
                'unresolved_dependencies': [],
                'epic_5': {'errors': [], 'missing': []},
                'write_enabled': False,
                'policies': {},
                'identifier_errors': [],
                'closure_validation_errors': [],
                'delta': 0,
                'pointer': {'blob_matches': True, 'counter_matches_active_plan': True},
            }
            with patch.dict(os.environ, {'GITHUB_STEP_SUMMARY': str(Path(directory) / 'summary.md')}), \
                 patch.object(program_run, 'policy_inventory', return_value=report), \
                 patch.object(engine, 'live_rules',
                              return_value={30582172: {'drift': [], 'unverified': ['READ_FAILED']}}):
                with self.assertRaisesRegex(SystemExit, 'RULESET_UNVERIFIED'):
                    engine.policy_preflight('fixture-sha')

    def test_policy_inventory_uses_active_ledger_and_ruby(self):
        import json
        from tools.program.program_run import policy_inventory, automation_traceability
        root = Path(__file__).resolve().parents[2]
        ledger = json.loads((root / engine.LEDGER).read_bytes())
        census = policy_inventory(root,ledger)
        self.assertGreater(census['inventory']['ruby'],0)
        self.assertEqual(census['declared'] - census['open'], census['delta'])
        self.assertEqual(census['job_bindings']['001'],'EXEC-000094')
        self.assertIn('.github/workflows/efx-m02.yml',automation_traceability(root,ledger)['references']['EXEC-000094'])
        self.assertFalse(census['formal_closure'])
        self.assertFalse(census['canonical_writeback'])

    def test_epic_rejects_duplicates_gaps_and_branch_activation(self):
        from tools.program.program_run import epic_inventory
        body = '| AUT-21.03 | creation | EXEC-000094 | tools/test.py | REVIEW |'
        result = epic_inventory(body + '\n' + body, {'EXEC-000094':{'status':'PARCIAL'}}, {'tools/test.py'})
        self.assertEqual(len(result['missing']),119)
        self.assertIn('INVALID_OR_DUPLICATE_ID',result['errors'])
        self.assertIn('UNAUTHORIZED_BRANCH_OPERATION',result['errors'])
        self.assertFalse(result['implementation_verified'])
