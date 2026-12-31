import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools.efx import stages


class ReadinessTargetTests(unittest.TestCase):
    """In a PR the wave is measured against the operational base, not the merge commit."""

    def run_readiness(self, wave_target):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            event = root / 'event.json'
            event.write_text(json.dumps({'pull_request': {'base': {'ref': 'ChuchuBeleza', 'sha': 'b' * 40}}}))
            (root / 'program').mkdir()
            (root / 'consolidation').mkdir()
            (root / 'program/macrolot-coverage.json').write_text(json.dumps({'source_commit': 'a' * 40}))
            (root / 'consolidation/wave-01-batch-execution.json').write_text(json.dumps({'target_commit': wave_target}))
            (root / 'consolidation/artifact-register-reconciliation.json').write_text('{}')
            env = {'GITHUB_ACTIONS': 'true', 'GITHUB_EVENT_NAME': 'pull_request',
                   'GITHUB_EVENT_PATH': str(event), 'GITHUB_SHA': 'a' * 40, 'RUNNER_TEMP': temp}
            with patch.dict(os.environ, env):
                stages.readiness()

    def test_pull_request_base_passes_the_identity_check(self):
        # The fixture is deliberately incomplete: reaching the next read proves identity passed.
        with self.assertRaises(KeyError):
            self.run_readiness('b' * 40)

    def test_any_other_target_is_rejected(self):
        with self.assertRaisesRegex(SystemExit, 'WAVE_SOURCE_IDENTITY_MISMATCH'):
            self.run_readiness('a' * 40)


if __name__ == '__main__':
    unittest.main()
