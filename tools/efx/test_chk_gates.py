"""A concluded CHK is written alone. Certification waits until every gate of that execution is written."""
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

    def test_one_concluded_gate_is_written_and_does_not_certify(self):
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
            self.assertTrue(criteria[0]['gate']['closed'])
            self.assertTrue(all('gate' not in row for row in criteria[1:]))
            self.assertFalse(certify(entry, root))

    def test_certification_waits_for_every_gate(self):
        criteria = [{'id': cid, 'status': 'NAO_APLICAVEL', 'justification': 'fora do nucleo'} for cid in CHK]
        entry = _entry(criteria)
        root = Path('.')
        for cid in CHK[:-1]:
            close_gate(entry, cid, root)
        self.assertFalse(certify(entry, root))
        close_gate(entry, CHK[-1], root)
        self.assertTrue(certify(entry, root))
        self.assertTrue(entry['formal_closure_check']['certified'])

    def test_the_live_ledger_has_nothing_to_write(self):
        path = ROOT / LEDGER
        before = path.read_bytes()
        result = apply_file(ROOT)
        self.assertEqual(result['writes'], [])
        self.assertEqual(result['certified'], [])
        self.assertFalse(result['file_written'])
        self.assertEqual(path.read_bytes(), before)
        self.assertEqual(json.loads(before)['version'], json.loads(path.read_bytes())['version'])


if __name__ == '__main__':
    unittest.main()
