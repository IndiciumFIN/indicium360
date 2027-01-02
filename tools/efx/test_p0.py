import copy
import json
import tempfile
import subprocess
import unittest
from unittest.mock import patch
from pathlib import Path

from tools.efx import checkpoints, counter, executors, p0, registers, stages
from tools.efx.executors import OPEN, Repo

ROOT = Path(__file__).resolve().parents[2]


class Checkpoints(unittest.TestCase):
    graph = {'A': [], 'B': ['A'], 'C': ['B'], 'D': []}

    def test_dependency_change_invalidates_transitively_only(self):
        before = checkpoints.keys('x', self.graph)
        changed = checkpoints.keys('x', {**self.graph, 'A': ['D']})
        self.assertNotEqual(before['C'], changed['C'])
        self.assertEqual(before['D'], changed['D'])

    def test_input_change_invalidates_everything(self):
        a, b = checkpoints.keys('x', self.graph), checkpoints.keys('y', self.graph)
        self.assertTrue(all(a[k] != b[k] for k in a))

    def test_cycle_rejected(self):
        with self.assertRaises(ValueError):
            checkpoints.keys('x', {'A': ['B'], 'B': ['A']})

    def test_replay_and_tamper(self):
        with tempfile.TemporaryDirectory() as temp:
            store = checkpoints.Store(temp)
            store.put('A', 'k', {'status': 'HOLD'})
            self.assertEqual(store.get('A', 'k'), {'status': 'HOLD'})
            self.assertIsNone(store.get('A', 'other'))
            target = Path(temp) / 'A.json'
            target.write_text(target.read_text().replace('HOLD', 'PASS'))
            self.assertIsNone(store.get('A', 'k'))


class Transaction(unittest.TestCase):
    def test_empty_validated_transaction_exports_empty_patch(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / 'repo'
            root.mkdir()
            subprocess.run(['git', 'init', '-q'], cwd=root, check=True)
            subprocess.run(['git', '-c', 'user.name=Fixture', '-c', 'user.email=fixture@example.invalid',
                            'commit', '-q', '--allow-empty', '-m', 'fixture'], cwd=root, check=True)
            export = Path(temp) / 'new' / 'candidate-registers'
            with patch.object(registers, 'proposals', return_value={}), patch.object(registers, 'VALIDATORS', ()):
                result = registers.dry_run(root, export=export)
            self.assertEqual(result['status'], 'VALIDATED_CANDIDATE')
            self.assertFalse(result['canonical_mutation'])
            self.assertEqual(result['operations'], 0)
            self.assertEqual((export / 'candidate.patch').read_bytes(), b'')

    def test_failed_test_operation_changes_nothing(self):
        document = {'remaining': 42}
        with self.assertRaises(ValueError):
            registers.apply(document, [{'op': 'replace', 'path': '/remaining', 'value': 1},
                                       {'op': 'test', 'path': '/remaining', 'value': 42}])
        self.assertEqual(document, {'remaining': 42})

    def test_no_file_written_when_one_proposal_fails(self):
        with tempfile.TemporaryDirectory() as temp:
            for name in ('a.json', 'b.json'):
                (Path(temp) / name).write_text('{"n":1}')
            with self.assertRaises(ValueError):
                registers.write(temp, {'a.json': [{'op': 'replace', 'path': '/n', 'value': 2}],
                                       'b.json': [{'op': 'test', 'path': '/n', 'value': 9}]})
            self.assertEqual((Path(temp) / 'a.json').read_text(), '{"n":1}')


class Controls(unittest.TestCase):
    def test_historical_closure_preserves_unapproved_records(self):
        from tools.efx.historical_closure import apply_official

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            ledger_path = root / executors.LEDGER
            ledger_path.parent.mkdir(parents=True)
            entries = []
            for number in range(1, 47):
                entries.append({
                    'id': f'EXEC-{number:06d}',
                    'status': 'CANDIDATE_PARTIAL',
                    'formal_closure_check': {'criteria': [
                        {'id': f'CHK-{criterion:02d}',
                         'status': 'PARCIAL' if criterion == 1 else 'PENDENTE',
                         'evidence': []}
                        for criterion in range(1, 14)]},
                })
            original = json.dumps({'entries': entries})
            ledger_path.write_text(original)
            result = apply_official(root)

            self.assertEqual(result['executions'], 46)
            self.assertEqual(result['criteria'], 598)
            self.assertEqual(result['closed_criteria'], 0)
            self.assertFalse(result['formal_closure'])
            self.assertTrue(result['preserved_historical_status'])
            self.assertEqual(ledger_path.read_text(), original)
            self.assertTrue(all(row['decision'] == 'NAO_FECHADO'
                                for row in result['specific_criteria']))

    def test_stage_coverage_accounts_for_active_execs_without_closing(self):
        import os

        repo = Repo(ROOT)
        sha = repo.git('rev-parse', 'HEAD').decode().strip()
        with tempfile.TemporaryDirectory() as temp:
            program = Path(temp) / 'program'
            program.mkdir()
            report = {'commit': sha, 'ledger_version': repo.ledger['version'], 'results': []}
            (program / 'macrolot-diagnostics.json').write_text(json.dumps(report))
            with patch.dict(os.environ, {'RUNNER_TEMP': temp, 'GITHUB_SHA': sha,
                                         'ORCHESTRATOR_RC': '0'}):
                stages.coverage()
            coverage = json.loads((program / 'macrolot-coverage.json').read_text())
            active = [row for row in repo.plan['items'] if row['status'] in OPEN]

            self.assertEqual(coverage['counts'], {'HOLD_NO_HANDLER': len(active)})
            self.assertEqual(coverage['computed_open'], len(active))
            self.assertFalse(coverage['formal_closure'])
            self.assertFalse(coverage['publication_authorized'])

    def test_trace_sitecustomize_records_python_calls_under_repository(self):
        import os
        import subprocess
        import sys

        with patch.dict(os.environ, {'EFX_TRACE_DIR': '', 'EFX_TRACE_ROOT': ''}):
            from tools.efx.trace import sitecustomize

        with tempfile.TemporaryDirectory() as temp:
            trace = Path(temp) / 'trace'
            trace.mkdir()
            trace_path = Path(sitecustomize.__file__).parent
            environment = os.environ.copy()
            environment.update({
                'PYTHONPATH': os.pathsep.join((str(trace_path), str(ROOT))),
                'EFX_TRACE_DIR': str(trace),
                'EFX_TRACE_ROOT': str(ROOT),
            })
            subprocess.run([sys.executable, '-B', '-c',
                            'from tools.efx.checkpoints import keys; keys("sha", {"A": []})'],
                           cwd=ROOT, env=environment, check=True, timeout=60,
                           capture_output=True, text=True)
            rows = [row for path in trace.glob('*.json') for row in json.loads(path.read_text())]

            self.assertTrue(any(row[0] == 'tools/efx/checkpoints.py' for row in rows))

    def test_candidate_execution_scope_accepts_pr_merge_without_accepting_main(self):
        from tools.efx.__main__ import candidate_execution_allowed

        pr = {'GITHUB_ACTIONS': 'true', 'GITHUB_EVENT_NAME': 'pull_request',
              'GITHUB_REF': 'refs/pull/13/merge', 'GITHUB_BASE_REF': 'ChuchuBeleza',
              'GITHUB_HEAD_REF': 'candidate'}
        self.assertTrue(candidate_execution_allowed(pr))
        self.assertFalse(candidate_execution_allowed({**pr, 'GITHUB_BASE_REF': 'main'}))
        self.assertFalse(candidate_execution_allowed({**pr, 'GITHUB_HEAD_REF': 'main'}))
        self.assertFalse(candidate_execution_allowed({**pr, 'GITHUB_ACTIONS': 'false'}))
        self.assertTrue(candidate_execution_allowed({
            'GITHUB_ACTIONS': 'true', 'GITHUB_EVENT_NAME': 'push',
            'GITHUB_REF': 'refs/heads/ChuchuBeleza'}))
        self.assertFalse(candidate_execution_allowed({
            'GITHUB_ACTIONS': 'true', 'GITHUB_EVENT_NAME': 'push',
            'GITHUB_REF': 'refs/heads/main'}))

    def test_branch_summary_separates_pr_merge_and_operational_sha(self):
        from tools.efx.__main__ import branch_summary

        operational, merge, side = 'a' * 40, 'b' * 40, 'c' * 40
        report = {'branches': {'ChuchuBeleza': operational, 'side': side},
                  'target': 'ChuchuBeleza', 'target_commit': operational}
        history = {'target': 'ChuchuBeleza', 'target_commit': operational, 'branch_count': 2,
                   'comparisons': [{'branch': 'side', 'target': 'ChuchuBeleza',
                                    'target_commit': operational, 'source_commit': side,
                                    'source_only': []}]}
        summary = branch_summary(report, history, merge, operational)
        self.assertEqual(summary['candidate_commit'], merge)
        self.assertEqual(summary['operational_commit'], operational)
        with self.assertRaisesRegex(ValueError, 'BRANCH_CENSUS_MISMATCH'):
            branch_summary(report, history, merge, merge)

    def test_pr_main_dispatches_with_pinned_operational_snapshot(self):
        import os
        import sys
        from tools.efx import __main__ as engine

        operational, side = 'a' * 40, 'b' * 40
        report = {'branches': {'ChuchuBeleza': operational, 'side': side},
                  'target': 'ChuchuBeleza', 'target_commit': operational}
        history = {'target': 'ChuchuBeleza', 'target_commit': operational, 'branch_count': 2,
                   'comparisons': [{'branch': 'side', 'target': 'ChuchuBeleza',
                                    'target_commit': operational, 'source_commit': side,
                                    'source_only': []}]}
        with tempfile.TemporaryDirectory() as temp:
            runner = Path(temp) / 'runner'
            program = runner / 'program'
            consolidation = runner / 'consolidation'
            consolidation.mkdir(parents=True)
            program.mkdir(parents=True)
            (program / 'wave-02-functional-execution.json').write_text('{}')
            for name, document in (
                    ('report.json', report),
                    ('branch-history-reconciliation.json', history),
                    ('wave-01-batch-execution.json', {}),
                    ('artifact-register-reconciliation.json', {})):
                (consolidation / name).write_text(json.dumps(document))
            event = Path(temp) / 'event.json'
            event.write_text(json.dumps({'pull_request': {'base': {
                'ref': 'ChuchuBeleza', 'sha': operational}}}))
            environment = {
                'GITHUB_ACTIONS': 'true',
                'GITHUB_EVENT_NAME': 'pull_request',
                'GITHUB_EVENT_PATH': str(event),
                'GITHUB_BASE_REF': 'ChuchuBeleza',
                'GITHUB_HEAD_REF': 'candidate',
                'GITHUB_REF': 'refs/pull/13/merge',
                'GITHUB_SHA': subprocess.check_output(
                    ['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
                'GITHUB_RUN_ID': '13',
                'GITHUB_RUN_ATTEMPT': '1',
                'RUNNER_TEMP': str(runner),
            }

            def run_pipeline(root, identity, actions, stop, resume):
                self.assertEqual(identity['sha'], environment['GITHUB_SHA'])
                self.assertEqual(stop, 'finalize')
                self.assertFalse(resume)
                (root / 'central-result.json').write_text(
                    json.dumps({'status': 'HOLD', 'open': 38, 'counter_delta': 0}))

            with patch.dict(os.environ, environment), patch.object(
                    sys, 'argv', ['tools.efx', '--all']), patch.object(
                        engine, 'pipeline', side_effect=run_pipeline) as pipeline:
                engine.main()
            self.assertEqual(pipeline.call_count, 1)

    def test_inventory_kernel_binding_is_fingerprinted_but_unqualified(self):
        from tools.execution.orchestrator import inventory_kernel_binding

        contract = {'status': 'CANDIDATE', 'fingerprint': 'b' * 64}
        inventory = {'source_commit': 'a' * 40, 'candidate_inventory_digest': 'c' * 64}
        with patch('tools.program.ci_impact.kernel_contract', return_value=contract):
            first = inventory_kernel_binding(ROOT, inventory)
            repeated = inventory_kernel_binding(ROOT, inventory)
            changed = inventory_kernel_binding(
                ROOT, {**inventory, 'candidate_inventory_digest': 'd' * 64})
        with patch('tools.program.ci_impact.kernel_contract',
                   return_value={**contract, 'fingerprint': 'e' * 64}):
            changed_contract = inventory_kernel_binding(ROOT, inventory)

        self.assertEqual(first['status'], 'CANDIDATE_BINDING_NOT_QUALIFIED')
        self.assertEqual(first, repeated)
        self.assertNotEqual(first['fingerprint'], changed['fingerprint'])
        self.assertNotEqual(first['fingerprint'], changed_contract['fingerprint'])
        self.assertEqual(first['required_execution'], 'FULL')
        self.assertFalse(first['semantic_qualification'])
        self.assertFalse(first['skip_authorized'])
        self.assertFalse(first['formal_closure'])
        self.assertFalse(first['canonical_writeback'])

    def test_inventory_kernel_binding_holds_without_kernel_contract(self):
        from tools.execution.orchestrator import inventory_kernel_binding

        inventory = {'source_commit': 'a' * 40, 'candidate_inventory_digest': 'b' * 64}
        for contract in ({'status': 'HOLD_MISSING_INTERFACE'},
                         {'status': 'CANDIDATE', 'fingerprint': 'not-a-digest'}):
            with self.subTest(contract=contract), patch(
                    'tools.program.ci_impact.kernel_contract', return_value=contract):
                result = inventory_kernel_binding(ROOT, inventory)
                self.assertEqual(result['status'], 'HOLD_KERNEL_CONTRACT')
                self.assertEqual(result['required_execution'], 'FULL')
                self.assertFalse(result['skip_authorized'])

    def test_inventory_kernel_binding_rejects_unpinned_inventory(self):
        from tools.execution.orchestrator import inventory_kernel_binding

        with self.assertRaisesRegex(ValueError, 'INVALID_INVENTORY_SOURCE_COMMIT'):
            inventory_kernel_binding(
                ROOT, {'source_commit': 'branch-name', 'candidate_inventory_digest': 'b' * 64})

    def test_every_open_execution_has_an_executor(self):
        repo = Repo(ROOT)
        missing = [r['id'] for r in repo.plan['items']
                   if r['status'] in OPEN and r['id'] not in executors.EXECUTORS]
        self.assertEqual(missing, [])

    def test_counter_reconciliation_is_stable_after_patch(self):
        repo = Repo(ROOT)
        found = counter.reconcile(repo)
        plan = copy.deepcopy(repo.plan)
        if found['status'] == 'HOLD_HISTORY_INVALID':
            self.assertEqual(found['patch'], [])
            self.assertTrue(any('error' in row for row in found['transitions']))
            return
        fixed = registers.apply(plan, found['patch'])
        self.assertEqual(fixed['remaining'], found['current']['open'])

    def test_passing_checks_never_make_unapproved_execution_eligible(self):
        repo = Repo(ROOT)
        results = {r['id']: {'status': 'CHECKS_PASSED_NOT_CLOSED', 'checks': []}
                   for r in repo.plan['items'] if r['status'] in OPEN}
        rows = p0.eligibility(repo, results)
        self.assertFalse([r['id'] for r in rows if r['eligible'] and r['open_criteria']])

    def test_certificate_detects_tampering(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            (folder / 'a.json').write_text('1')
            before = p0.certify(folder)
            (folder / 'a.json').write_text('2')
            self.assertNotEqual(before, p0.certify(folder))


class CounterValidation(unittest.TestCase):
    def test_invalid_active_population(self):
        for items, remaining, error in [
            ([{'status': 'PLANEJADO'}], 1, 'INVALID_EXECUTION_ID'),
            ([{'id': 'A', 'status': 'PLANEJADO'}] * 2, 2, 'DUPLICATE_EXECUTION_ID'),
            ([{'id': 'A', 'status': 'PLANEJADO'}], None, 'INVALID_REMAINING_COUNTER'),
            ([{'id': 'A', 'status': 'PLANEJADO'}], True, 'INVALID_REMAINING_COUNTER'),
            ([{'id': 'A', 'status': 'PLANEJADO'}], -1, 'INVALID_REMAINING_COUNTER'),
        ]:
            with self.subTest(error=error, remaining=remaining):
                ledger = {'entries': [{'completion_plan': {'items': items, 'remaining': remaining}}]}
                with self.assertRaisesRegex(ValueError, error):
                    counter.census(ledger)


class PlanResolution(unittest.TestCase):
    def test_official_selector_and_historical_overlap(self):
        row = {'id': 'A', 'status': 'PLANEJADO'}
        plan = {'items': [row], 'remaining': 1}
        ledger = {'entries': [{'completion_plan': copy.deepcopy(plan)},
                              {'completion_plan': plan}]}
        ref = {'active_plan_selector': 'latest entries[].completion_plan',
               'execution_ids': ['A']}
        self.assertIs(counter.resolve_plan(ledger, ref), plan)
        with self.assertRaisesRegex(ValueError, 'PLAN_REFERENCE_MISMATCH'):
            counter.resolve_plan(ledger, {**ref, 'execution_ids': ['B']})
        ledger['entries'][0]['completion_plan']['items'].append(row)
        with self.assertRaisesRegex(ValueError, 'DUPLICATE_EXECUTION_ID'):
            counter.resolve_plan(ledger, ref)

    def test_unknown_status_rejected(self):
        ledger = {'entries': [{'completion_plan': {
            'items': [{'id': 'A', 'status': 'UNKNOWN'}], 'remaining': 1}}]}
        with self.assertRaisesRegex(ValueError, 'UNKNOWN_EXECUTION_STATUS'):
            counter.census(ledger)


class HistoricalCounter(unittest.TestCase):
    def git_mock(self, **answers):
        from unittest.mock import Mock

        def git(*args):
            if args[:2] == ('rev-parse', '--is-shallow-repository'):
                return answers.get('shallow', b'false\n')
            if args[0] not in answers:
                raise AssertionError('unexpected git call: ' + ' '.join(args))
            return answers[args[0]]

        repo = Mock()
        repo.git.side_effect = git
        return repo

    def test_invalid_history_blocks_candidate(self):
        repo = Repo(ROOT)
        with patch.object(counter, 'history', return_value=[{'error': 'UNREADABLE_LEDGER'}]):
            result = counter.reconcile(repo)
        self.assertEqual(result['status'], 'HOLD_HISTORY_INVALID')
        self.assertEqual(result['patch'], [])

    def test_shallow_history_does_not_invent_an_origin(self):
        from unittest.mock import Mock
        repo = Mock()
        repo.git.return_value = b'true\n'
        self.assertEqual(counter.history(repo), [{'error': 'SHALLOW_HISTORY'}])
        repo.ledger = {'entries': [], 'version': 'x'}
        with patch.object(counter, 'census', return_value={'declared': 42, 'open': 38, 'items': 51, 'merged': 13}), \
             patch.object(counter, 'formal_population', return_value={'pending': []}), \
             patch.object(counter, 'legacy_obligations', return_value={'complete': False}):
            result = counter.reconcile(repo)
        self.assertEqual(result['status'], 'HOLD_HISTORY_INVALID')
        self.assertIsNone(result['origin'])
        self.assertEqual(result['patch'], [])

    def test_legacy_missing_counter_is_recorded(self):
        legacy = {'entries': [{'completion_plan': {
            'items': [{'id': 'A', 'status': 'PLANEJADO'}]}}]}
        repo = self.git_mock(log=b'legacy\n', **{'show': json.dumps(legacy).encode()})
        self.assertEqual(counter.history(repo), [
            {'commit': 'legacy', 'status': 'HISTORICAL_COUNTER_NOT_DECLARED'}])

    def test_unreadable_history_is_recorded(self):
        repo = self.git_mock(log=b'bad\n', **{'show': b'not json'})
        self.assertEqual(counter.history(repo), [
            {'commit': 'bad', 'error': 'UNREADABLE_LEDGER'}])

    def test_real_history_resolves_the_preserved_delta(self):
        repo = Repo(ROOT)
        transitions = [row for row in counter.history(repo) if 'delta' in row]
        known = (
            ('d12b77d42ca570b3b7f3882283eabb85f495d200', '0.87.0', -3),
            ('ee9474ab813b081a9036764bcfed891f0b9cda1d', '0.94.0', 4),
        )
        import subprocess
        shallow = subprocess.check_output(
            ['git', '-C', str(ROOT), 'rev-parse', '--is-shallow-repository'],
            text=True).strip() == 'true'
        reachable = [row for row in known if subprocess.call(
            ['git', '-C', str(ROOT), 'cat-file', '-e', row[0] + '^{commit}'],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) == 0]
        observed = [(row['commit'], row['ledger_version'], row['delta'])
                    for row in transitions if row['commit'] in {item[0] for item in known}]
        self.assertEqual(observed, reachable)
        item = next(row for row in repo.plan['items'] if row['id'] == 'EXEC-000073')
        recorded = item['implementation_checkpoint']['counter_reconciliation']
        self.assertEqual(recorded['disposition'], 'HISTORICAL_COUNTER_RECONCILED')
        self.assertEqual(recorded['origin_commit'], 'ee9474ab813b081a9036764bcfed891f0b9cda1d')
        self.assertEqual(recorded['previous_declared_remaining'], 42)
        self.assertEqual(recorded['declared_remaining'], 38)
        self.assertEqual(recorded['operational_remaining'], 38)
        self.assertTrue(recorded['applied'])
        self.assertFalse(recorded['formal_closure'])
        found = counter.reconcile(repo)
        plans = [entry['completion_plan'] for entry in repo.ledger['entries']
                 if entry.get('completion_plan', {}).get('items')]
        self.assertIs(repo.plan, plans[-1])
        self.assertEqual(found['current']['declared'], plans[-1]['remaining'])
        self.assertEqual(found['current']['declared'], 38)
        self.assertEqual(found['current']['open'], 38)
        if shallow:
            self.assertEqual(found['status'], 'HOLD_HISTORY_INVALID')
            self.assertIsNone(found['origin'])
            self.assertEqual(found['patch'], [])
            return
        self.assertEqual(reachable, list(known))
        self.assertEqual(found['status'], 'CONSISTENT')
        self.assertEqual(found['origin']['commit'], 'ee9474ab813b081a9036764bcfed891f0b9cda1d')
        self.assertEqual(found['origin']['delta'], 4)
        self.assertTrue(found['origin']['applied'])
        self.assertEqual(found['patch'], [])



class ExpandedFormalPlan(unittest.TestCase):
    def fixture(self):
        def row(number, status):
            return {'id': f'EXEC-{number:06d}', 'status': status,
                    'formal_closure_check': {'status': 'PENDENTE_VALIDACAO',
                        'criteria': [{'id': f'CHK-{i:02d}', 'status': 'PENDENTE', 'evidence': []}
                                     for i in range(1, 14)]}}
        original, merged, active = row(1, 'CANDIDATE_PARTIAL'), row(2, 'MERGED'), row(3, 'PARCIAL')
        merged['merger'] = {'successor': active['id']}
        active['merged_from'] = [merged['id']]
        active['historical_reconciliation'] = [{'id': original['id']}]
        plan = {'items': [merged, active], 'remaining': 1}
        return {'version': 'test', 'entries': [original, {'id': active['id'],
                'completion_plan': plan}]}, plan

    def test_expansion_keeps_all_ids_and_does_not_reopen_operational_queue(self):
        ledger, plan = self.fixture()
        before = copy.deepcopy(ledger)
        result = counter.expanded_formal_plan(ledger, plan)
        self.assertEqual(result['execution_ids'], ['EXEC-000001', 'EXEC-000002', 'EXEC-000003'])
        self.assertEqual(result['pending_formal_ids'], result['execution_ids'])
        self.assertEqual(result['counts'], {'HISTORICAL_REVIEW': 1, 'MERGED_REVIEW': 1, 'EXECUTION_QUEUE': 1})
        self.assertEqual(result['criterion_count'], 39)
        self.assertEqual([r['review_refs'] for r in result['items']], [['EXEC-000003'], ['EXEC-000003'], []])
        self.assertEqual(ledger, before)
        self.assertFalse(result['publication_authorized'])
        self.assertFalse(result['formal_closure_inferred'])

    def test_missing_reciprocal_or_historical_link_is_explicit_hold(self):
        ledger, plan = self.fixture()
        plan['items'][1].pop('merged_from')
        plan['items'][1].pop('historical_reconciliation')
        result = counter.expanded_formal_plan(ledger, plan)
        self.assertEqual([r['review_disposition'] for r in result['items'][:2]],
                         ['HOLD_ROUTE_REQUIRED', 'HOLD_ROUTE_REQUIRED'])

    def test_reject_tampered_projection(self):
        ledger, plan = self.fixture()
        result = counter.expanded_formal_plan(ledger, plan)
        for update in ({'publication_authorized': True}, {'formal_closure_inferred': True},
                       {'pending_formal_ids': []}, {'execution_ids': []}):
            with self.subTest(update=update), self.assertRaisesRegex(ValueError, 'INVALID_FORMAL_PLAN'):
                counter.validate_expanded_formal_plan({**result, **update})

    def test_existing_transaction_stages_expansion_idempotently(self):
        from tools.execution.orchestrator import (REGISTER_POINTERS, reconciliation_diagnostics,
            register_candidates, materialize_candidate_batch, stage_candidate_batch)
        ledger, plan = self.fixture()
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            original = root / executors.LEDGER
            original.parent.mkdir(parents=True)
            original.write_text(json.dumps(ledger))
            for path, keys in REGISTER_POINTERS:
                pointer = {'execution_ids': [r['id'] for r in plan['items']],
                           'active_plan_selector': 'latest entries[].completion_plan'}
                doc = pointer
                for key in reversed(keys):
                    doc = {key: doc}
                target = root / path
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(json.dumps(doc))
            proposals = register_candidates(root, ledger, plan, reconciliation_diagnostics(ledger, plan))
            batch = materialize_candidate_batch(root, proposals)
            self.assertEqual(len(batch['files']), len(REGISTER_POINTERS))
            proof = stage_candidate_batch(root, batch)
            self.assertEqual(proof['replay_operation_count'], 0)
            self.assertEqual(json.loads(original.read_text()), ledger)
            for path, keys in REGISTER_POINTERS:
                current = json.loads((root / path).read_text())
                candidate = json.loads(next(f['content'] for f in batch['files'] if f['path'] == path))
                for key in keys:
                    current, candidate = current[key], candidate[key]
                self.assertNotIn('formal_plan', current)
                self.assertEqual(candidate['formal_plan']['execution_ids'], ['EXEC-000001','EXEC-000002','EXEC-000003'])
                self.assertEqual(current['execution_ids'], candidate['execution_ids'])

    def test_repository_population_has_no_untracked_exec(self):
        repo = Repo(ROOT)
        result = counter.expanded_formal_plan(repo.ledger, repo.plan)
        expected = {r['id'] for r in repo.ledger['entries']} | {r['id'] for r in repo.plan['items']}
        self.assertEqual(set(result['execution_ids']), expected)
        self.assertEqual(len(result['execution_ids']), len(expected))
        self.assertEqual({r['id'] for r in result['items'] if r['lane'] == 'EXECUTION_QUEUE'},
                         {r['id'] for r in repo.plan['items'] if r['status'] in OPEN})
        self.assertEqual(set(result['pending_formal_ids']),
                         {r['id'] for r in counter.formal_population(repo.ledger)['pending']})


class IdentifierReconciliation(unittest.TestCase):
    def test_other_ids_point_at_existing_execs_without_certification(self):
        import json
        from tools.program.program_run import identifier_links
        repo = Repo(ROOT)
        master = json.loads((ROOT / 'planning/p.m.master-plan.plan.json').read_text())
        known = {row['id'] for row in repo.ledger['entries']} | {row['id'] for row in repo.plan['items']}
        report = identifier_links(master, known)
        self.assertEqual(report['errors'], [])
        self.assertFalse(report['certified'])
        self.assertFalse(report['formal_closure'])
        self.assertEqual(report['fronts'], 48)
        self.assertEqual(report['groups'], {'group': 10, 'layer': 16, 'module': 12, 'vertical': 12})
        self.assertTrue(all(row['status'] == 'PLANNED' and row['link_status'] == 'CANDIDATE'
                            for row in master['activities']))


if __name__ == '__main__':
    unittest.main()
