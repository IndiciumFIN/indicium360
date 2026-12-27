import hashlib
import unittest
from pathlib import Path
from integrity_audit import candidate_document, candidate_rows, integrity_audit


def pointer(**extra):
    base = {'consistent': False, 'version_matches': False}
    base.update(extra)
    return base


class Tests(unittest.TestCase):
    def test_historical_match_does_not_certify_head_or_sha256(self):
        register = {'source_commit': 'source', 'artifacts': [
            {'path': 'a', 'blob_sha': '1'}, {'path': 'b', 'blob_sha': '2'}]}
        report = integrity_audit(register, {'a': '1', 'b': '2'}, {}, pointer(), 'head')
        self.assertEqual(report['status'], 'HOLD')
        self.assertTrue(report['source_exact'])
        self.assertEqual(report['head_blob_matches'], 0)
        self.assertEqual(report['register_describes'], 'DECLARED_SOURCE_COMMIT_NOT_HEAD')
        self.assertIn('LEDGER_POINTER_INCONSISTENT', report['holds'])
        self.assertIn('FINGERPRINT_DEPENDENCIES_ABSENT', report['holds'])
        self.assertFalse(report['content_sha256_verified'])
        self.assertFalse(report['certified'])
        self.assertFalse(report['formal_closure'])
        self.assertFalse(report['canonical_writeback'])

    def test_source_mismatch_fails(self):
        register = {'source_commit': 'source', 'artifacts': [{'path': 'a', 'blob_sha': '1'}]}
        report = integrity_audit(register, {'a': '9'}, {'a': '9'}, pointer(consistent=True), 'source')
        self.assertEqual(report['status'], 'FAIL')
        self.assertEqual(report['source_mismatches'][0]['source'], '9')

    def test_unregistered_source_file_fails(self):
        register = {'source_commit': 'same', 'artifacts': [{'path': 'a', 'blob_sha': '1'}]}
        report = integrity_audit(register, {'a': '1', 'extra': '2'}, {'a': '1'}, pointer(consistent=True), 'same')
        self.assertEqual(report['status'], 'FAIL')
        self.assertEqual(report['source_unregistered'], ['extra'])

    def test_head_candidate_records_both_hashes_and_does_not_apply(self):
        raw = b'payload'
        rows = candidate_rows([('tools/a.py', 'a' * 40, raw)])
        self.assertEqual(rows[0]['content_sha256'], hashlib.sha256(raw).hexdigest())
        self.assertEqual(rows[0]['pilot_ref'], 'PIL-PYTHON_TOOL')
        document = candidate_document('b' * 40, rows)
        self.assertFalse(document['passes_register_validator'])
        self.assertFalse(document['applied'])
        self.assertFalse(document['canonical_writeback'])
        self.assertEqual(document['blocker'], 'VALIDATOR_NOT_RUN')

    def test_pointer_blob_repair_stays_outside_the_authorized_transaction(self):
        import sys
        sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
        from tools.execution.orchestrator import validate_register_candidate
        from validators.dependency_fingerprints import digest_bytes
        body = {'active_execution_plan': {'blob_sha': 'a' * 40}}
        raw = json_bytes(body)
        proposal = {'path': 'planning/p.m.master-plan.plan.json', 'input_sha256': digest_bytes(raw),
                    'operations': [{'op': 'test', 'path': '/active_execution_plan/blob_sha', 'value': 'a' * 40},
                                   {'op': 'replace', 'path': '/active_execution_plan/blob_sha', 'value': 'b' * 40}]}
        with self.assertRaisesRegex(ValueError, 'UNAUTHORIZED_FIELD'):
            validate_register_candidate(raw, proposal)


def json_bytes(value):
    import json
    return json.dumps(value).encode()
