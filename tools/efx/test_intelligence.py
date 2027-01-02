"""EXEC-000090 EXEC-000091 EXEC-000092 EXEC-000093 EXEC-000094 EXEC-000095 EXEC-000096."""
import unittest
from graphlib import CycleError
from unittest.mock import Mock

from tools.efx.intelligence import changes, inventory, kind, links, ordered, review
from tools.efx.qualification import counters_match


class Intelligence(unittest.TestCase):
    def test_inventory(self):
        repo = Mock()
        repo.git.side_effect = [b'head base other', b'R100\0old name\0new\0D\0gone\0']
        base, delta = changes(repo, 'head')
        self.assertEqual((base, delta), ('base', {'new': ('R100', 'old name'), 'gone': ('D', None)}))

    def test_alignment(self):
        p = dict(version='v', status_counts={'OPEN': 2}, declared_remaining=2, open_by_status=2)
        self.assertTrue(counters_match([p]*3, 'v', {'OPEN': 2}, 2, 2))
        self.assertFalse(counters_match([p, p, dict(p, version='old')], 'v', {'OPEN': 2}, 2, 2))

    def test_alias(self):
        rows, direct, unknown, conflicts = inventory({'b': ('100644','sha')},
            [dict(path='b', aliases=['a'], blob_sha='sha')], {'b': ('R100','a')}, {'a': {'E'}}, {'E'})
        self.assertEqual((direct, unknown, conflicts, rows[0]['gaps']), (['E'], [], [], []))

    def test_conflict(self):
        rows, _, unknown, conflicts = inventory({'b': ('100644','sha')},
            [dict(path='b', aliases=['a']), dict(path='c', aliases=['a'])],
            {'b': ('R100','a')}, {'a': {'E'}}, {'E'})
        self.assertEqual(conflicts, ['a'])
        self.assertEqual(unknown, ['b'])
        self.assertIn('RENAME_UNRECONCILED', rows[0]['gaps'])

    def test_reference(self):
        row = dict(code=['a'], tests=['t'], ci_steps=[dict(workflow='w')])
        ref = links({'EXEC-000093': row})
        self.assertEqual(ref['w'], {'EXEC-000093'})
        self.assertEqual(inventory({}, [], {'a': ('D', None)}, ref, {'EXEC-000093'})[1], ['EXEC-000093'])

    def test_orphan(self):
        with self.assertRaisesRegex(ValueError, 'UNRESOLVED_EXEC'):
            inventory({}, [], {'a': ('D', None)}, {'a': {'foreign'}}, set())
        self.assertEqual(inventory({}, [], {'a': ('D', None)}, {}, set())[2], ['a'])

    def test_discovery(self):
        self.assertEqual([kind(p) for p in ('tools/test_a.py', '.github/workflows/a.yml', 'run.rb')],
                         ['test', 'workflow', 'script'])

    def test_no_inferred_coverage(self):
        self.assertEqual(kind('docs/workflows/a.yml'), 'artifact')
        self.assertEqual(kind('tools/test_a.py.md'), 'artifact')
        self.assertFalse(links({}).get('tools/test_a.py'))

    def test_order(self):
        self.assertEqual(ordered([dict(id='A', dependencies=['Z']), dict(id='Z')]), ['Z','A'])
        with self.assertRaises(CycleError):
            ordered([dict(id='A', dependencies=['A'])])
        with self.assertRaises(ValueError):
            ordered([dict(id='A', dependencies=['B'])])

    def test_review(self):
        row = dict(id='e', status='HOLD_CHECKS', checks=[dict(name='check', ok=False, observed=0)])
        self.assertEqual(review({'e': row}, ['e']), ['e'])
        row['checks'][0]['ok'] = True
        row['status'] = 'CHECKS_PASSED_NOT_CLOSED'
        self.assertEqual(review({'e': row}, ['e']), [])

    def test_forgery(self):
        row = dict(id='e', status='CHECKS_PASSED_NOT_CLOSED', checks=[dict(name='x', ok=False, observed=0)])
        for check in (row['checks'][0], dict(name='x', ok=True, formal_closure=True, observed=1),
                      dict(name='x', ok=1, observed=1)):
            with self.assertRaises(ValueError):
                review({'e': dict(row, checks=[check])}, ['e'])
        with self.assertRaises(ValueError):
            review({}, ['e'])
