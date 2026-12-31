import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from tools.program import archive_rulesets


class RulesetArchiveTests(unittest.TestCase):
    def _repository(self, root):
        subprocess.run(['git', 'init', '-q', str(root)], check=True)
        subprocess.run(['git', '-C', str(root), 'config', 'user.name', 'Archive Test'], check=True)
        subprocess.run(['git', '-C', str(root), 'config', 'user.email', 'archive-test@example.invalid'], check=True)
        sources = {}
        for name, content in (
            ('source/RS-001.json', b'{"name":"RS-001"}\n'),
            ('source/RS-002.json', b'{"name":"RS-002"}\n'),
        ):
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content)
            subprocess.run(['git', '-C', str(root), 'add', name], check=True)
        subprocess.run(['git', '-C', str(root), 'commit', '-qm', 'Add ruleset sources'], check=True)
        commit = subprocess.check_output(['git', '-C', str(root), 'rev-parse', 'HEAD'], text=True).strip()
        for name in ('source/RS-001.json', 'source/RS-002.json'):
            blob = subprocess.check_output(['git', '-C', str(root), 'rev-parse', f'HEAD:{name}'],
                                           text=True).strip()
            sources[name] = (commit, blob)
        return sources

    def test_pinned_sources_are_present_and_match_expected_blobs(self):
        root = Path(__file__).resolve().parents[2]
        for source_path, (commit, expected_blob) in archive_rulesets.SOURCES.items():
            actual = subprocess.check_output(
                ['git', '-C', str(root), 'rev-parse', f'{commit}:{source_path}'],
                text=True).strip()
            self.assertEqual(actual, expected_blob, source_path)

    def test_archives_exact_sources_with_provenance_and_is_idempotent(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            sources = self._repository(root)
            with patch.object(archive_rulesets, 'SOURCES', sources):
                self.assertTrue(archive_rulesets.archive(root))
                index_path = root / archive_rulesets.INDEX_PATH
                index = json.loads(index_path.read_text())
                self.assertEqual(len(index['entries']), 2)
                for row in index['entries']:
                    original = subprocess.check_output(
                        ['git', '-C', str(root), 'show', f"{row['source_commit']}:{row['source_path']}"])
                    archived = (root / row['archive_path']).read_bytes()
                    self.assertEqual(archived, original)
                self.assertFalse(archive_rulesets.archive(root))

    def test_refuses_to_overwrite_a_conflicting_archive(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            sources = self._repository(root)
            with patch.object(archive_rulesets, 'SOURCES', sources):
                archive_rulesets.archive(root)
                row = json.loads((root / archive_rulesets.INDEX_PATH).read_text())['entries'][0]
                (root / row['archive_path']).write_text('conflict')
                with self.assertRaisesRegex(ValueError, 'ARCHIVE_FILE_COLLISION'):
                    archive_rulesets.archive(root)


if __name__ == '__main__':
    unittest.main()
