import base64, io, struct, tempfile, unittest, zipfile, zlib, hashlib, json
from pathlib import Path
from unittest.mock import patch
from branch_backup import run
from dependency_extraction import extract
from disposition import build, prove
from format_validation import manifest, validate
from identity import path_collisions, resolve_aliases
from m02_run import execute, operational_pin
from ownership import classify_path
from secret_scan import scan, scan_bytes


class PinSelection(unittest.TestCase):
    def test_consolidation_targets_pull_request_base_branch(self):
        workflow = (Path(__file__).resolve().parents[2] / '.github/workflows/efx-m02.yml').read_text()
        self.assertIn(
            'TARGET_BRANCH: ${{ github.event.pull_request.base.ref || github.ref_name }}',
            workflow)
        self.assertIn('--target "$TARGET_BRANCH"', workflow)
        self.assertNotIn('--target "$GITHUB_REF_NAME"', workflow)

    def test_pr_uses_operational_base_not_merge_sha(self):
        with tempfile.TemporaryDirectory() as d:
            event = Path(d) / 'event.json'
            event.write_text(json.dumps({'pull_request': {'base': {'ref': 'ChuchuBeleza', 'sha': 'a'*40}}}))
            env = {'GITHUB_ACTIONS': 'true', 'GITHUB_EVENT_NAME': 'pull_request',
                   'GITHUB_EVENT_PATH': str(event), 'GITHUB_SHA': 'b'*40}
            self.assertEqual(operational_pin(env), 'a'*40)
            event.write_text(json.dumps({'pull_request': {'base': {'ref': 'main', 'sha': 'a'*40}}}))
            with self.assertRaisesRegex(ValueError, 'INVALID_OPERATIONAL_BASE'):
                operational_pin(env)

    def test_operational_push_and_local(self):
        self.assertIsNone(operational_pin({}))
        env = {'GITHUB_ACTIONS': 'true', 'GITHUB_EVENT_NAME': 'push',
               'GITHUB_REF': 'refs/heads/ChuchuBeleza', 'GITHUB_SHA': 'b'*40}
        self.assertEqual(operational_pin(env), 'b'*40)
        with self.assertRaisesRegex(ValueError, 'INVALID_OPERATIONAL_REF'):
            operational_pin(dict(env, GITHUB_REF='refs/heads/main'))

    def test_consolidation_uses_operational_pin(self):
        import os
        import consolidation_ci

        branches = {'ChuchuBeleza': 'a'*40, 'side': 'b'*40}
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source, output = root / 'source', root / 'output'
            source.mkdir()
            (source / 'report.json').write_text(json.dumps({'branches': branches}))
            event = root / 'event.json'
            event.write_text(json.dumps({'pull_request': {'base': {
                'ref': 'ChuchuBeleza', 'sha': branches['ChuchuBeleza']}}}))
            env = {'GITHUB_ACTIONS': 'true', 'GITHUB_EVENT_NAME': 'pull_request',
                   'GITHUB_EVENT_PATH': str(event)}
            with patch.dict(os.environ, env), patch.object(
                    consolidation_ci, 'build', side_effect=RuntimeError('BUILD_SENTINEL')) as build:
                with self.assertRaisesRegex(RuntimeError, 'BUILD_SENTINEL'):
                    consolidation_ci.execute(source, output)
            build.assert_called_once_with(source / 'mirror.git', branches,
                                          target='ChuchuBeleza')


class Repo(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.tmp = Path(t.name)
        self.repo = self.tmp / 'repo'
        run('init', '-b', 'ChuchuBeleza', self.repo)
        self.git('config', 'user.name', 'Test')
        self.git('config', 'user.email', 'test@example.invalid')

    def git(self, *a):
        return run('-C', self.repo, *a).decode().strip()

    def commit(self, files):
        for name, body in files.items():
            path = self.repo / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(body)
        self.git('add', '-A')
        self.git('commit', '-m', 'x')
        return self.git('rev-parse', 'HEAD')


class Dependencies(Repo):
    def test_workflow_command_discovery(self):
        from dependency_extraction import workflow_commands
        files = {'tools/efx/__main__.py', 'tools/program/validate.rb',
                 'tools/m02/test_a.py', 'tests/test_b.py', 'tests/helper.py'}
        source = """python3 -B -m tools.efx
ruby tools/program/validate.rb
for suite in tools/m02 tests; do
    python3 -B -m unittest discover -s "$suite" -p 'test_*.py'
done
python3 missing.py
"""
        found, missing = workflow_commands(source, files)
        self.assertEqual(found, files - {'tests/helper.py'})
        self.assertEqual(missing, {'COMMAND:missing.py'})
        inline = source.replace('do\n    ', 'do ').replace("'test_*.py'\ndone", "'test_*.py'; done")
        self.assertEqual(workflow_commands(inline, files), (found, missing))
        dynamic = inline.replace('tools/m02 tests; do', '$unknown; do')
        self.assertIn('TEST_DISCOVERY:$suite', workflow_commands(dynamic, files)[1])


    def test_resolves_and_reports_broken(self):
        head = self.commit({'pkg/a.py': 'from pkg import b\nfrom .gone import x\nimport os\n', 'pkg/b.py': '',
                            'docs/r.md': '[ok](../pkg/b.py) [no](missing.md) [web](https://example.invalid/x.md)',
                            '.github/workflows/w.yml': 'run: python -m pkg.a\n'})
        r = extract(self.repo, head)
        self.assertIn(['pkg/a.py', 'pkg/b.py'], r['edges'])
        self.assertIn(['docs/r.md', 'pkg/b.py'], r['edges'])
        self.assertIn(['.github/workflows/w.yml', 'pkg/a.py'], r['edges'])
        self.assertEqual(sorted(u[1] for u in r['unresolved']), ['.gone.x', 'missing.md'])

    def test_dynamic_imports_and_local_workflow_dependencies(self):
        head = self.commit({
            'pkg/a.py': 'import importlib\nimportlib.import_module("pkg.b")\n__import__("pkg.c")\nimportlib.import_module(target)\nimportlib.import_module(".relative")\n',
            'pkg/b.py': '', 'pkg/c.py': '',
            '.github/workflows/w.yml': 'jobs:\n  local:\n    uses: ./.github/workflows/reusable.yml\n  action:\n    steps:\n      - uses: ./.github/actions/local\n      - uses: ./.github/actions/missing\n',
            '.github/workflows/reusable.yml': 'name: reusable\n',
            '.github/actions/local/action.yml': 'name: local\n'})
        report = extract(self.repo, head)
        for edge in [
            ['pkg/a.py', 'pkg/b.py'], ['pkg/a.py', 'pkg/c.py'],
            ['.github/workflows/w.yml', '.github/workflows/reusable.yml'],
            ['.github/workflows/w.yml', '.github/actions/local/action.yml'],
        ]:
            self.assertIn(edge, report['edges'])
        for gap in [
            ['pkg/a.py', 'DYNAMIC_IMPORT_TARGET:4'],
            ['pkg/a.py', 'DYNAMIC_RELATIVE_IMPORT:.relative'],
            ['.github/workflows/w.yml', './.github/actions/missing'],
        ]:
            self.assertIn(gap, report['unresolved'])

    def test_computed_import_strings(self):
        import ast
        from dependency_extraction import literal_string
        for expression, expected in [
            ('"pkg." + "b"', 'pkg.b'),
            ('f"pkg.{\'c\'}"', 'pkg.c'),
            ('"pkg." + target', None),
            ('f"pkg.{target}"', None),
            ('f"{\'pkg\'!r}"', None),
            ('factory()', None),
        ]:
            with self.subTest(expression=expression):
                self.assertEqual(literal_string(ast.parse(expression, mode='eval').body), expected)
        head = self.commit({'pkg/a.py': 'importlib.import_module("pkg." + "b")\nimportlib.import_module(f"pkg.{\'c\'}")\nimportlib.import_module("pkg." + target)\n',
                            'pkg/b.py': '', 'pkg/c.py': ''})
        report = extract(self.repo, head)
        self.assertIn(['pkg/a.py', 'pkg/b.py'], report['edges'])
        self.assertIn(['pkg/a.py', 'pkg/c.py'], report['edges'])
        self.assertIn(['pkg/a.py', 'DYNAMIC_IMPORT_TARGET:3'], report['unresolved'])

    def test_invalid_source_is_skipped_not_executed(self):
        r = extract(self.repo, self.commit({'bad.py': 'def (:'}))
        self.assertEqual(r['skipped'], [['bad.py', 'UNPARSEABLE']])


class Formats(unittest.TestCase):
    def test_json_and_python(self):
        self.assertEqual(validate('a.json', b'{"a":1}'), 'PASS')
        self.assertEqual(validate('a.json', b'{"a":1,"a":2}'), 'FAIL')
        self.assertEqual(validate('a.json', b'NaN'), 'FAIL')
        self.assertEqual(validate('a.py', b'def ('), 'FAIL')

    def test_binary(self):
        chunk = b'IEND'
        good = b'\x89PNG\r\n\x1a\n' + struct.pack('>I', 0) + chunk + struct.pack('>I', zlib.crc32(chunk))
        self.assertEqual(validate('a.png', good), 'PASS')
        self.assertEqual(validate('a.png', good[:-1] + b'\x00'), 'FAIL')
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, 'w') as z:
            z.writestr('../x', 'y')
        self.assertEqual(validate('a.zip', buffer.getvalue()), 'FAIL')
        self.assertEqual(validate('a.zip', b'nope'), 'FAIL')

    def test_unknown_stays_on_hold(self):
        self.assertEqual(validate('a.woff2', b'x'), 'HOLD_UNSUPPORTED_FORMAT')
        self.assertEqual(validate('a.md', b'x'), 'HOLD_ENCODING_ONLY')

    def test_manifest(self):
        data = {'d/a': b'1', 'd/SHA256SUMS': (hashlib.sha256(b'1').hexdigest() + '  ./a\n').encode()}
        self.assertEqual(manifest(data, data.get)[0]['status'], 'PASS')
        data['d/extra'] = b'x'
        missed = manifest(data, data.get)[0]
        self.assertEqual(missed['status'], 'FAIL')
        self.assertIn('d/extra', missed['mismatches'])
        del data['d/extra']
        data['d/a'] = b'2'
        self.assertEqual(manifest(data, data.get)[0]['mismatches'], ['d/a'])


class Identity(unittest.TestCase):
    def test_chain_conflict_cycle(self):
        r = resolve_aliases([('a', 'b'), ('b', 'c'), ('x', 'y'), ('x', 'z'), ('m', 'n'), ('n', 'm')])
        self.assertEqual(r['resolved'], {'a': 'c', 'b': 'c'})
        self.assertEqual(r['conflicts'], {'x': ['y', 'z']})
        self.assertEqual(r['cycles'], [['m', 'n']])

    def test_empty_rejected(self):
        with self.assertRaises(ValueError):
            resolve_aliases([('', 'a')])

    def test_collisions(self):
        self.assertEqual(path_collisions(['A.md', 'a.md', 'b']), [['A.md', 'a.md']])

    def test_ownership(self):
        self.assertEqual(classify_path('efx/x', 'ChuchuBeleza'), 'EFX_EXCLUSIVE')
        self.assertEqual(classify_path('tests/x', 'ChuchuBeleza'), 'EFX_SHARED')
        self.assertEqual(classify_path('teste/x', 'ChuchuBeleza'), 'UNCLASSIFIED')


class Disposition(Repo):
    def make(self):
        self.commit({'old.txt': 'history'})
        self.git('rm', '-q', 'old.txt')
        self.commit({'same.txt': 's', 'conflict.txt': 'ChuchuBeleza', 'new/name.txt': 'dup'})
        self.git('checkout', '-q', '-b', 'side')
        self.commit({'conflict.txt': 'side', 'name.txt': 'dup', 'old.txt': 'history', 'only.txt': 'o'})
        self.git('checkout', '-q', 'ChuchuBeleza')
        return {'ChuchuBeleza': self.git('rev-parse', 'ChuchuBeleza'), 'side': self.git('rev-parse', 'side')}

    def test_every_class_and_proof(self):
        branches = self.make()
        rows = build(self.repo, branches)
        got = {r['path']: r['classification'] for r in rows if r['branch'] == 'side'}
        self.assertEqual(got, {'conflict.txt': 'HOLD', 'name.txt': 'DUPLICATE', 'old.txt': 'ARCHIVE',
                               'only.txt': 'INCORPORATE', 'same.txt': 'PRESERVE', 'new/name.txt': 'PRESERVE'})
        self.assertTrue(prove(self.repo, branches, rows)['complete'])
        self.assertFalse(any(r['deletion_authorized'] for r in rows))

    def test_proof_detects_lost_row(self):
        branches = self.make()
        self.assertFalse(prove(self.repo, branches, build(self.repo, branches)[1:])['complete'])


class Security(Repo):
    def test_detects_without_leaking(self):
        token = 'ghp_' + 'A' * 36
        self.commit({'k.txt': token})
        r = scan(self.repo / '.git')
        self.assertEqual(r['findings'][0]['patterns'], ['GITHUB_TOKEN'])
        self.assertNotIn(token, str(r))

    def test_clean(self):
        self.assertEqual(scan_bytes(b'nothing here'), [])


class IsolatedBackup(Repo):
    def test_explicit_refs_and_restore(self):
        from branch_backup import backup, restore, assert_isolated_refs
        head = self.commit({'a.txt': 'candidate'})
        self.git('branch', 'main')
        self.git('branch', 'side')
        self.git('tag', 'fixture')
        self.git('update-ref', 'refs/custom/fixture', head)
        before = self.git('show-ref')
        bundle = self.tmp / 'isolated.bundle'
        report = backup(str(self.repo), bundle, isolated=True)
        self.assertEqual(set(report['branches']), {'refs/heads/ChuchuBeleza', 'refs/heads/side'})
        self.assertEqual(report['tags'], {'refs/tags/fixture': head})
        self.assertNotIn(b'refs/heads/main', run('bundle', 'list-heads', bundle))
        self.assertNotIn(b'refs/custom/', run('bundle', 'list-heads', bundle))
        self.assertEqual(restore(bundle, report['branches'], report['sha256'],
                                 report['tags'], isolated=True), report['trees'])
        self.assertEqual(self.git('show-ref'), before)
        self.assertFalse(report['deletion_authorized'])
        with self.assertRaises(ValueError):
            assert_isolated_refs(self.repo)
        with self.assertRaises(ValueError):
            restore(bundle, report['branches'], '0' * 64, report['tags'], isolated=True)


class EndToEnd(Repo):
    def test_run_holds_and_never_closes(self):
        self.commit({'a.json': '{}'})
        self.git('checkout', '-q', '-b', 'side')
        self.commit({'b.py': 'x=1'})
        self.git('checkout', '-q', 'ChuchuBeleza')
        self.git('branch', 'main')
        before = self.git('show-ref')
        r = execute(str(self.repo), self.tmp / 'out')
        self.assertEqual(self.git('show-ref'), before)
        self.assertEqual(set(r['branches']), {'ChuchuBeleza', 'side'})
        self.assertNotIn(b'refs/heads/main', run('bundle', 'list-heads', self.tmp / 'out' / 'branches.bundle'))
        self.assertEqual(r['gates']['G08_no_loss']['status'], 'PASS_CANDIDATE')
        self.assertEqual(r['gates']['G10_closure']['status'], 'HOLD')
        self.assertFalse(r['formal_closure'])
        self.assertTrue((self.tmp / 'out' / 'branches.bundle').is_file())

    def test_pinned_snapshot_with_remote_advance(self):
        pinned = self.commit({'a.json': '{}'})
        observed = self.commit({'b.json': '{}'})
        before = self.git('show-ref')
        output = self.tmp / 'pinned'
        report = execute(str(self.repo), output, pinned=pinned)
        self.assertEqual(report['branches']['ChuchuBeleza'], pinned)
        self.assertEqual(json.loads((output / 'operational-snapshot.json').read_text()),
                         {'pinned': pinned, 'observed_remote': observed, 'effective': pinned})
        self.assertEqual(self.git('show-ref'), before)
        self.assertEqual(report['gates']['G10_closure']['status'], 'HOLD')
        self.assertFalse(report['formal_closure'])

    def test_pinned_divergent_history_refused(self):
        self.commit({'a.json': '{}'})
        self.git('checkout', '-q', '-b', 'side')
        pinned = self.commit({'side.json': '{}'})
        self.git('checkout', '-q', 'ChuchuBeleza')
        self.commit({'other.json': '{}'})
        with self.assertRaisesRegex(ValueError, 'OPERATIONAL_HISTORY_DIVERGED'):
            execute(str(self.repo), self.tmp / 'divergent', pinned=pinned)

    def test_invalid_pinned_sha_refused(self):
        self.commit({'a.json': '{}'})
        with self.assertRaisesRegex(ValueError, 'INVALID_OPERATIONAL_SHA'):
            execute(str(self.repo), self.tmp / 'invalid', pinned='HEAD')

    def test_missing_pinned_commit_refused(self):
        self.commit({'a.json': '{}'})
        missing = 'f' * 40
        with self.assertRaisesRegex(ValueError, 'MISSING_OPERATIONAL_COMMIT'):
            execute(str(self.repo), self.tmp / 'missing', pinned=missing)

    def test_existing_output_refused(self):
        self.commit({'a.json': '{}'})
        (self.tmp / 'out').mkdir()
        with self.assertRaises(FileExistsError):
            execute(str(self.repo), self.tmp / 'out')


if __name__ == '__main__':
    unittest.main()
