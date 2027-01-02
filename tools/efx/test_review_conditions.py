"""The unsigned review payload must already satisfy both checks, and must not apply them."""
import unittest

from tools.efx.__main__ import isolation_dependency_paths
from tools.efx.review_conditions import build_conditions, runtime_section
from tools.program.program_run import ROOT, git


class ReviewConditionTests(unittest.TestCase):
    def test_runtime_section_certifies_only_a_closed_graph(self):
        graph = {'commit': 'sha', 'edges': [['wf', 'a']], 'coverage': 'STATIC_LITERAL_REFERENCES',
                 'unresolved': [], 'skipped': []}
        runtime, accepted = runtime_section(graph, ['wf'], [])
        self.assertTrue(accepted)
        self.assertTrue(isolation_dependency_paths(
            graph, ['wf'], [], {'source_commit': 'sha', 'runtime': runtime})['transitive_certification'])
        runtime, accepted = runtime_section(graph, ['wf'], [{'path': 'wf', 'line': 1}])
        self.assertFalse(accepted)

    def test_repository_payload_is_ready_and_not_concluded(self):
        head = git(ROOT, 'rev-parse', 'HEAD')[1].strip()
        document = build_conditions(ROOT, head)
        self.assertEqual(document['source_commit'], head)
        self.assertEqual(document['decision'], 'CONDITIONS_READY')
        self.assertTrue(document['checks']['trace_accepted_by_module_trace'])
        self.assertTrue(document['checks']['transitive_payload_accepted'])
        self.assertFalse(document['checks']['independent_review_present'])
        self.assertFalse(document['module_reconciliation'])
        self.assertFalse(document['transitive_certification'])
        self.assertEqual(document['blockers'], ['INDEPENDENT_REVIEW_SIGNATURE'])
        self.assertFalse(document['formal_closure'] or document['certified']
                         or document['canonical_writeback'])
        self.assertEqual(document['m10']['missing_executions'], [])
        self.assertEqual(len(document['m10']['traces']), 97)
        self.assertTrue(all(row['binds_criterion'] is False and row['outcome'] == 'PASS'
                            for row in document['m10']['traces']))
