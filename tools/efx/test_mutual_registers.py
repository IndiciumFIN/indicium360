import subprocess
import tempfile
import unittest
from pathlib import Path

from tools.efx import executors, intelligence

PATH = 'MAIN-INVENTORY.json'


class Repo:
    def __init__(self, root):
        self.root = root

    def git(self, *args):
        return subprocess.check_output(
            ['git', '-c', 'user.name=t', '-c', 'user.email=t@t', '-c', 'commit.gpgsign=false', *args],
            cwd=self.root)


class OneWriteBehindTests(unittest.TestCase):
    """Only the version replaced by the last write is tolerated; anything older is still stale."""

    def test_only_the_immediately_previous_blob_is_accepted(self):
        with tempfile.TemporaryDirectory() as temp:
            repo = Repo(temp)
            repo.git('init', '-q')
            blobs = []
            for text in ('one', 'two', 'three'):
                (Path(temp) / PATH).write_text(text)
                repo.git('add', PATH)
                repo.git('commit', '-qm', text)
                blobs.append(repo.git('rev-parse', 'HEAD:' + PATH).decode().strip())
            for blob, expected in zip(blobs, (set(), {PATH}, set())):
                records = [{'path': PATH, 'blob_sha': blob}]
                self.assertEqual(intelligence.one_write_behind(repo, 'HEAD', records), expected)

    def test_register_check_tolerates_only_one_write_on_mutual_registers(self):
        other = 'notes.json'
        with tempfile.TemporaryDirectory() as temp:
            repo = Repo(temp)
            repo.git('init', '-q')
            blobs = {PATH: [], other: []}
            for text in ('one', 'two', 'three'):
                for path in blobs:
                    (Path(temp) / path).write_text(path + text)
                repo.git('add', '-A')
                repo.git('commit', '-qm', text)
                for path in blobs:
                    blobs[path].append(repo.git('rev-parse', 'HEAD:' + path).decode().strip())
            def fingerprints(mutual, plain):
                records = [{'path': PATH, 'blob_sha': mutual}, {'path': other, 'blob_sha': plain}]
                repo.tree = lambda: {p: ('100644', b[-1]) for p, b in blobs.items()}
                repo.json = lambda _: {'artifacts': records}
                return {c['name']: c['ok'] for c in executors.exec_073(repo)}['register_fingerprints_current']
            self.assertTrue(fingerprints(blobs[PATH][1], blobs[other][2]))
            self.assertFalse(fingerprints(blobs[PATH][0], blobs[other][2]))
            self.assertFalse(fingerprints(blobs[PATH][2], blobs[other][1]))


if __name__ == '__main__':
    unittest.main()
