import subprocess
import tempfile
import unittest
from pathlib import Path

from tools.efx import intelligence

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


if __name__ == '__main__':
    unittest.main()
