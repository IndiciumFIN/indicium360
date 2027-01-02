"""A completed run qualifies only the executions whose own steps passed."""
import unittest

from tools.efx.ci_qualification import qualify


def _run(**extra):
    run = {'status': 'completed', 'conclusion': 'success', 'run_id': 11,
           'head_sha': 'a' * 40, 'workflow': '.github/workflows/efx-m02.yml',
           'jobs': [{'name': 'JOB_003-EXEC_000067_operational_scope', 'conclusion': 'success'}]}
    run.update(extra)
    return run


class CiQualificationTests(unittest.TestCase):
    def test_a_running_or_failed_run_is_rejected(self):
        execution = {'id': 'EXEC-000067', 'ci_steps': []}
        with self.assertRaisesRegex(ValueError, 'CI_NOT_COMPLETE'):
            qualify([execution], _run(status='in_progress', conclusion=''))
        with self.assertRaisesRegex(ValueError, 'CI_NOT_COMPLETE'):
            qualify([execution], _run(conclusion='failure'))

    def test_missing_steps_and_other_workflows_stay_gaps(self):
        rows = {row['execution']: row for row in qualify([
            {'id': 'EXEC-000001', 'ci_steps': []},
            {'id': 'EXEC-000047', 'ci_steps': [
                {'workflow': '.github/workflows/pilot-candidate.yml', 'step': 'JOB_012_exec_000047_act_010'}]},
            {'id': 'EXEC-000067', 'ci_steps': [
                {'workflow': '.github/workflows/efx-m02.yml', 'step': 'JOB_003_exec_000067_act_010'}]},
        ], _run())['rows']}
        self.assertEqual(rows['EXEC-000001']['result'], 'GAP')
        self.assertIn('NO_DIRECT_CI_STEP', rows['EXEC-000001']['gaps'])
        self.assertIn('WORKFLOW_NOT_IN_RUN:.github/workflows/pilot-candidate.yml', rows['EXEC-000047']['gaps'])
        self.assertEqual(rows['EXEC-000067']['result'], 'QUALIFIED')
        self.assertFalse(qualify([{'id': 'EXEC-000067', 'ci_steps': [
            {'workflow': '.github/workflows/efx-m02.yml', 'step': 'JOB_018_exec_000097_act_010'}]}],
            _run(jobs=[{'name': 'JOB_018-EXEC_000097_register_pr', 'conclusion': 'skipped'}]))['rows'][0]['result']
                        == 'QUALIFIED')
