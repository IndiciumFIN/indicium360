import json
import unittest
from pathlib import Path

from tools.efx import intelligence

ROOT = Path(__file__).resolve().parents[2]


class FileOwnershipTests(unittest.TestCase):
    """EXEC-000090: a declared owner must name one existing file and one known execution."""

    def test_valid_rows_are_returned(self):
        document = {'files': [{'path': 'a', 'owner': 'OWNER'}]}
        self.assertEqual(intelligence.declared_owners(document, {'a'}, {'OWNER'}), {'a': 'OWNER'})

    def test_unknown_path_unknown_owner_and_second_owner_fail(self):
        row = {'path': 'a', 'owner': 'OWNER'}
        for rows, paths, known in (([row], set(), {'OWNER'}),
                                   ([row], {'a'}, set()),
                                   ([row, dict(row)], {'a'}, {'OWNER'})):
            with self.assertRaises(ValueError):
                intelligence.declared_owners({'files': rows}, paths, known)

    def test_ownership_with_consumers(self):
        row = dict(path='a.py', owner='A', reason='coverage', activity_ref='act', consumer_execs=['B'])
        result = intelligence.reconcile_ownership({'files': [row]}, {'a.py','test_a.py'},
            {'A','B'}, {'act':'A'}, {})
        self.assertEqual(result['a.py']['consumers'], ['B'])
        self.assertEqual(result['test_a.py']['suggestions'], ['A'])
        self.assertEqual(result['test_a.py']['state'], 'HOLD_REVIEW')
        self.assertIsNone(result['test_a.py']['primary'])

    def test_ownership_conflict(self):
        row = dict(path='a', owner='A', reason='test', activity_ref='act')
        for delta in (dict(consumer_execs=['A']), dict(consumer_execs=['Z']),
                      dict(activity_ref='B'), dict(reason=''), dict(consumer_execs=['B','B'])):
            with self.assertRaises(ValueError):
                intelligence.reconcile_ownership({'files':[dict(row, **delta)]},
                    {'a'}, {'A','B'}, {'act':'A'}, {})

    def test_runtime_scope(self):
        from tools.efx.__main__ import isolation_dependency_paths
        graph = dict(commit='sha', edges=[['wf','a']], coverage='STATIC_LITERAL_REFERENCES',
                     unresolved=[], skipped=[])
        def run(review):
            return isolation_dependency_paths(graph, ['wf'], [], review)
        baseline = run({})
        self.assertFalse(baseline['transitive_certification'])
        runtime = dict(graph_sha256=baseline['graph_sha256'], roots=['wf'], complete=True,
                       edges=[['a','b']], covered=['a','b','wf'], unresolved=[], violations=[])
        proof = dict(source_commit='sha', runtime=runtime)
        self.assertTrue(run(proof)['transitive_certification'])
        for delta in (dict(covered=['wf','a']), dict(violations=['b']), dict(complete=False),
                      dict(unresolved=['unknown']), dict(graph_sha256='old')):
            self.assertFalse(run(dict(proof, runtime=dict(runtime, **delta)))['transitive_certification'])
        self.assertFalse(run(dict(proof, source_commit='stale'))['transitive_certification'])

    def test_independent_trace(self):
        from tools.program.program_run import module_trace
        row = dict(execution='A', implementation='a.py', test='test_a.py', requirement='r',
                   implementation_blob='a', test_blob='b', outcome='PASS', evidence_sha256='1'*64)
        def check(rows):
            review = dict(source_commit='head', m10=dict(candidate='candidate', accepted_drift={}, traces=rows))
            return module_trace(review, 'head', 'candidate', {}, ['A'], {'a.py':'a','test_a.py':'b'})
        self.assertTrue(check([row]))
        for rows in ([], [row,row], [dict(row,outcome='SKIP')], [dict(row,test_blob='other')],
                     [dict(row,evidence_sha256='')], [dict(row,execution='B')]):
            self.assertFalse(check(rows))

    def test_register_matches_the_decisions_in_the_report(self):
        register = json.loads((ROOT / intelligence.OWNERSHIP).read_text(encoding='utf-8'))
        lines = (ROOT / register['source']).read_text(encoding='utf-8-sig').splitlines()[1:]
        decided = {line.split(';')[0]: line.split(';')[-1] for line in lines if line.split(';')[-1]}
        self.assertEqual({r['path']: r['owner'] for r in register['files']}, decided)


if __name__ == '__main__':
    unittest.main()
