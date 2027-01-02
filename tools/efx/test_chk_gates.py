"""A concluded CHK is a candidate operation. The canonical ledger stays untouched."""
import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from tools.efx.chk_gates import CHK, LEDGER, apply, apply_file, close_gate, certify

ROOT = Path(__file__).resolve().parents[2]


def _entry(criteria):
    return {'id': 'EXEC-000099', 'formal_closure_check': {'status': 'PENDENTE_VALIDACAO', 'criteria': criteria}}


class ChkGateTests(unittest.TestCase):
    def test_an_open_gate_is_not_written(self):
        criteria = [{'id': cid, 'status': 'PENDENTE', 'evidence': []} for cid in CHK]
        entry = _entry(criteria)
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaises(ValueError):
                close_gate(entry, 'CHK-01', Path(folder))
        self.assertNotIn('gate', criteria[0])
        self.assertNotIn('certified', entry['formal_closure_check'])

    def test_one_concluded_gate_is_recorded_and_does_not_certify(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / 'note.md').write_bytes(b'ok')
            digest = hashlib.sha256(b'ok').hexdigest()
            criteria = [{'id': cid, 'status': 'PENDENTE', 'evidence': []} for cid in CHK]
            criteria[0] = {'id': 'CHK-01', 'status': 'APROVADO',
                           'evidence': ['file:note.md#sha256:' + digest]}
            entry = _entry(criteria)
            result = apply({'entries': [entry]}, root)
            self.assertEqual([row['criterion'] for row in result['writes']], ['CHK-01'])
            self.assertEqual(result['certified'], [])
            self.assertEqual(criteria[0]['gate']['evidence_scope'], 'INTEGRITY_ONLY')
            self.assertFalse(criteria[0]['gate']['reviewer_authenticated'])
            self.assertTrue(all('gate' not in row for row in criteria[1:]))
            self.assertFalse(certify(entry, root))

    def test_not_applicable_alone_does_not_certify_without_authorization(self):
        criteria = [{'id': cid, 'status': 'NAO_APLICAVEL', 'justification': 'fora do nucleo'} for cid in CHK]
        entry = _entry(criteria)
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for cid in CHK:
                close_gate(entry, cid, root)
            self.assertFalse(certify(entry, root))
            (root / 'authorization.md').write_bytes(b'authorized')
            digest = hashlib.sha256(b'authorized').hexdigest()
            self.assertTrue(certify(entry, root, 'file:authorization.md#sha256:' + digest))
            self.assertTrue(entry['formal_closure_check']['certified'])

    def test_a_certified_execution_is_not_rewritten(self):
        criteria = [{'id': cid, 'status': 'NAO_APLICAVEL', 'justification': 'fora',
                     'gate': {'closed': True}} for cid in CHK]
        entry = _entry(criteria)
        entry['formal_closure_check']['certified'] = True
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaises(ValueError):
                close_gate(entry, 'CHK-01', Path(folder))
        result = apply({'entries': [entry]}, Path('.'))
        self.assertEqual(result['writes'], [])

    def test_approved_evidence_does_not_cite_files_rewritten_later(self):
        import json
        from tools.efx.chk_semantics import VOLATILE
        from validators.validate_registers import validate_execution_closure
        ledger = json.loads((ROOT / LEDGER).read_text(encoding='utf-8'))
        self.assertEqual(validate_execution_closure(ledger, ROOT), [])
        for entry in ledger['entries']:
            objects = [entry, *((entry.get('completion_plan') or {}).get('items') or [])]
            for item in objects:
                for row in (item.get('formal_closure_check') or {}).get('criteria') or []:
                    if row.get('status') != 'APROVADO':
                        continue
                    paths = [ref.split('#', 1)[0][5:] for ref in row.get('evidence') or []]
                    self.assertTrue(paths, item['id'] + ':' + row['id'])
                    self.assertFalse(set(paths) & VOLATILE, item['id'] + ':' + row['id'])

    def test_the_canonical_ledger_is_not_written_without_authorization(self):
        path = ROOT / LEDGER
        before = path.read_bytes()
        result = apply_file(ROOT)
        self.assertEqual(result['status'], 'AUTHORIZATION_REQUIRED')
        self.assertFalse(result['file_written'] or result['canonical_mutation'])
        self.assertEqual(path.read_bytes(), before)
        self.assertEqual(json.loads(before)['version'], json.loads(path.read_bytes())['version'])


if __name__ == '__main__':
    unittest.main()
