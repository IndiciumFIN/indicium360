import subprocess, unittest

from tools.efx.stages import PILOT_SHA, PILOT_TAG, pilot_baseline


class PilotBaselineTests(unittest.TestCase):
    def test_reads_preserved_tag(self):
        calls = []
        def git(*args):
            calls.append(args)
            return (PILOT_SHA + '\n').encode()
        self.assertEqual(pilot_baseline(git), PILOT_SHA)
        self.assertEqual(calls, [('rev-parse', '--verify', PILOT_TAG + '^{commit}')])

    def test_missing_tag(self):
        def git(*args):
            raise subprocess.CalledProcessError(128, args)
        with self.assertRaisesRegex(SystemExit, 'PILOT_BASELINE_TAG_MISSING'):
            pilot_baseline(git)

    def test_moved_tag(self):
        with self.assertRaisesRegex(SystemExit, 'PILOT_BASELINE_MISMATCH'):
            pilot_baseline(lambda *args: b'0' * 40)
