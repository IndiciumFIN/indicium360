"""Semantic content can match and still must not close a gate. Prose never matches."""
import subprocess
import tempfile
import unittest
from pathlib import Path

from tools.efx.chk_semantics import evaluate, evaluate_all
from tools.efx.delivery_matrix import CRITERIA

ROOT = Path(__file__).resolve().parents[2]


def _execution(identity, **extra):
    criteria = [{'id': criterion, 'status': 'PENDENTE', 'evidence': []} for criterion in CRITERIA]
    row = {'id': identity, 'subactivities': [], 'owned_artifacts': [], 'dependencies': [],
           'criteria': criteria, 'certificate': 'HOLD'}
    row.update(extra)
    return row


class ChkSemanticTests(unittest.TestCase):
    def test_prose_is_not_a_decision_or_a_validator_result(self):
        execution = _execution('EXEC-000099')
        for criterion in execution['criteria']:
            if criterion['id'] in {'CHK-01', 'CHK-06'}:
                criterion['evidence'] = ['M01 register reconciliation validator']
        rows = {row['criterion']: row for row in evaluate(execution, {}, ROOT)}
        self.assertEqual(rows['CHK-01']['verdict'], 'AWAITING_PERSON')
        self.assertEqual(rows['CHK-01']['evidence_kind'], 'PROSE')
        self.assertFalse(rows['CHK-01']['semantic_ok'])
        self.assertIn('PROSE_NOT_EVIDENCE', rows['CHK-06']['gaps'])
        self.assertFalse(rows['CHK-06']['semantic_ok'])
        self.assertTrue(all(not row['accepted'] and not row['writes_ledger'] for row in rows.values()))

    def test_a_reconciled_activity_is_semantic_and_still_open(self):
        execution = _execution('EXEC-000099', subactivities=[
            {'id': 'EXEC-000099-01', 'activity': 'Reconciliar o escopo', 'status': 'PENDENTE'}])
        row = next(item for item in evaluate(execution, {}, ROOT) if item['criterion'] == 'CHK-02')
        self.assertTrue(row['semantic_ok'])
        self.assertEqual(row['verdict'], 'SEMANTIC_OK')
        self.assertFalse(row['formal_closure'])

    def test_an_empty_activity_list_is_not_reconciled(self):
        row = next(item for item in evaluate(_execution('EXEC-000099'), {}, ROOT)
                   if item['criterion'] == 'CHK-02')
        self.assertFalse(row['semantic_ok'])
        self.assertIn('NO_ACTIVITY', row['gaps'])

    def test_a_matching_blob_is_identity_and_not_approval(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            subprocess.check_call(['git', 'init'], cwd=root, stdout=subprocess.DEVNULL)
            (root / 'a.txt').write_text('a', encoding='utf-8')
            subprocess.check_call(['git', 'add', 'a.txt'], cwd=root)
            subprocess.check_call(['git', '-c', 'user.email=t@example.com', '-c', 'user.name=t',
                                   'commit', '-m', 'a'], cwd=root, stdout=subprocess.DEVNULL)
            matched = next(item for item in evaluate(
                _execution('EXEC-000099', owned_artifacts=['a.txt']), {}, root)
                if item['criterion'] == 'CHK-03')
            self.assertTrue(matched['semantic_ok'])
            self.assertEqual(matched['verdict'], 'SEMANTIC_OK')
            (root / 'a.txt').write_text('changed', encoding='utf-8')
            changed = next(item for item in evaluate(
                _execution('EXEC-000099', owned_artifacts=['a.txt']), {}, root)
                if item['criterion'] == 'CHK-03')
            self.assertFalse(changed['semantic_ok'])
            self.assertIn('ARTIFACT_MISMATCH', changed['gaps'])

    def test_the_live_tree_refuses_prose_and_closes_nothing(self):
        report = evaluate_all(ROOT)
        self.assertEqual(report['instances'], report['executions'] * len(CRITERIA))
        self.assertGreater(report['prose_refused'], 0)
        rows = report['rows']
        awaiting = [row for row in rows if row['verdict'] == 'AWAITING_PERSON']
        self.assertEqual(len(awaiting), report['executions'] * 3)
        self.assertTrue(all(row['criterion'] in {'CHK-10', 'CHK-12', 'CHK-13'} for row in awaiting))
        self.assertTrue(all(row['semantic_ok'] for row in rows if row['criterion'] == 'CHK-01'))
        self.assertFalse(report['formal_closure'] or report['writes_ledger'] or report['accepted'])
        self.assertTrue(all(row['verdict'] in {'SEMANTIC_OK', 'SEMANTIC_GAP', 'AWAITING_PERSON'} for row in report['rows']))
        self.assertTrue(all(row['verdict'] == 'SEMANTIC_OK' for row in report['rows'] if row['semantic_ok']))
        self.assertTrue(all(not row['semantic_ok'] for row in report['rows'] if row['evidence_kind'] == 'PROSE'
                            and row['criterion'] not in {'CHK-02', 'CHK-03', 'CHK-04', 'CHK-05'}))


if __name__ == '__main__':
    unittest.main()
