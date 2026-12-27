import subprocess
import tempfile
import unittest
from pathlib import Path

from tools.efx.capability_inventory import branch_only_sources, census

BODY = '    total = 0\n    for item in values:\n        if item > 0:\n            total += item * 2\n    return total\n'


class CapabilityCatalogTest(unittest.TestCase):
    def build(self, files):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        root = Path(folder.name)
        for name, text in files.items():
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding='utf-8')
        return census(root)

    def test_submodule_and_relative_imports_are_not_unused(self):
        found = self.build({'pkg/__init__.py': '', 'pkg/a.py': 'from pkg import b\nfrom . import c\n',
                            'pkg/b.py': '', 'pkg/c.py': ''})
        self.assertEqual(found['unused_paths'], ['pkg/a.py'])

    def test_catalog_duplicates_errors_and_languages(self):
        found = self.build({'x.py': 'def one(values):\n' + BODY, 'y.py': 'def two(values):\n' + BODY,
                            'bad.py': 'def (:\n', 's.sh': 'run() {\n  :\n}\n',
                            'w.js': 'export function show() {}\n'})
        self.assertEqual(found['duplicate_bodies'], [['x.py:one', 'y.py:two']])
        self.assertEqual([e['path'] for e in found['parse_errors']], ['bad.py'])
        self.assertEqual({r['name'] for r in found['records']}, {'one', 'two', 'run', 'show'})
        self.assertIn('x.py:one', found['unreferenced_functions'])
        self.assertFalse(found['deletion_authorized'])
        self.assertFalse(found['certified'])

    def test_ci_reachability_follows_imports(self):
        found = self.build({'.github/workflows/ci.yml': 'run: python -m pkg.main\n', 'pkg/__init__.py': '',
                            'pkg/main.py': 'from pkg.used import f\n', 'pkg/used.py': 'def f():\n    pass\n',
                            'pkg/idle.py': ''})
        self.assertEqual(found['not_reachable_from_ci_paths'], ['pkg/idle.py'])

    def test_old_versions_are_separated_from_new_branch_work(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)

            def git(*args):
                subprocess.run(['git', '-c', 'user.name=t', '-c', 'user.email=t@t', *args],
                               cwd=root, check=True, capture_output=True)

            def commit(name, text):
                (root / name).write_text(text, encoding='utf-8')
                git('add', '.')
                git('commit', '-qm', name)
            git('init', '-q')
            commit('a.py', 'old = 1\n')
            git('update-ref', 'refs/remotes/origin/stale', 'HEAD')
            git('checkout', '-qb', 'side')
            commit('new.py', 'new = 1\n')
            git('update-ref', 'refs/remotes/origin/side', 'HEAD')
            git('checkout', '-q', '-')
            commit('a.py', 'old = 2\n')
            found = {row['path']: row['disposition'] for row in branch_only_sources(root)}
            self.assertEqual(found, {'a.py': 'SUPERSEDED_CANDIDATE', 'new.py': 'REVIEW_REQUIRED'})

    def test_branch_reconciliation_keeps_exclusive_content(self):
        from tools.efx.branch_reconciliation import reconcile
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)

            def git(*args):
                subprocess.run(['git', '-c', 'user.name=t', '-c', 'user.email=t@t', *args],
                               cwd=root, check=True, capture_output=True)

            def commit(name, text):
                (root / name).write_text(text, encoding='utf-8')
                git('add', '.')
                git('commit', '-qm', name)

            git('init', '-q', '-b', 'base')
            commit('a.py', 'base\n')
            base = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=root, text=True).strip()
            git('update-ref', 'refs/remotes/origin/ChuchuBeleza', base)
            git('checkout', '-qb', 'side')
            commit('extra.py', 'only here\n')
            git('update-ref', 'refs/remotes/origin/efx', 'HEAD')
            git('checkout', '-qb', 'other', base)
            commit('outside.py', 'other project\n')
            git('update-ref', 'refs/remotes/origin/indicium360', 'HEAD')
            git('checkout', '-q', base)
            report = reconcile(root)
            self.assertEqual(report['fetch'], 'PARTIAL_FETCH')
            self.assertEqual(report['segregated'], ['indicium360'])
            self.assertEqual(report['distinct_divergent'], 1)
            self.assertEqual(report['distinct_absent'], 1)
            self.assertEqual(report['distinct_renamed'], 0)
            self.assertFalse(report['deletion_authorized'] or report['copied'] or report['certified'])
            efx = {row['branch']: row for row in report['rows'] if row['status'] == 'EFX'}
            self.assertEqual(efx['efx']['absent_path_and_blob'], 1)
            self.assertEqual(efx['efx']['renamed_blob'], 0)
            self.assertEqual(efx['efx']['disposition'], 'REVIEW_REQUIRED')
            self.assertEqual(efx['ChuchuBeleza']['disposition'], 'BASELINE')


if __name__ == '__main__':
    unittest.main()
