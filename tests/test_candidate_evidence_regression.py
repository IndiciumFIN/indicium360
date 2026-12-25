import hashlib
import tempfile
import unittest
from pathlib import Path

from tools.execution.orchestrator import (
    validate_functional_evidence_batch,
    validate_candidate_review_structure,
    candidate_restore_snapshot,
)


class CandidateEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        (self.root / "evidence.txt").write_bytes(b"synthetic evidence")
        self.row = dict(id="CASE-1", executor="executor", build="synthetic",
                        observed="expected result", file="evidence.txt",
                        sha256=hashlib.sha256(b"synthetic evidence").hexdigest(),
                        status="PASSOU")

    def check(self, rows):
        return validate_functional_evidence_batch(["CASE-1"], rows, self.root)

    def test_valid_evidence_is_not_certification(self):
        self.assertEqual(self.check([self.row])["status"], "EVIDENCE_CHECKED_NOT_CERTIFIED")

    def test_failed_case_not_counted_as_passed(self):
        self.assertEqual(self.check([dict(self.row, status="FALHOU")])["passed"], 0)

    def test_missing_case(self):
        with self.assertRaisesRegex(ValueError, "COVERAGE_MISMATCH"):
            self.check([])

    def test_duplicate_case(self):
        with self.assertRaisesRegex(ValueError, "COVERAGE_MISMATCH"):
            self.check([self.row, self.row])

    def test_hash_mismatch(self):
        with self.assertRaisesRegex(ValueError, "HASH_MISMATCH"):
            self.check([dict(self.row, sha256="0" * 64)])

    def test_path_escape(self):
        with self.assertRaisesRegex(ValueError, "INVALID_EVIDENCE_PATH"):
            self.check([dict(self.row, file="../outside.txt")])

    def test_missing_executor(self):
        with self.assertRaisesRegex(ValueError, "MISSING_EVIDENCE_FIELD"):
            self.check([dict(self.row, executor=" ")])

    def test_invalid_result(self):
        with self.assertRaisesRegex(ValueError, "INVALID_FUNCTIONAL_RESULT"):
            self.check([dict(self.row, status="UNKNOWN")])

    def test_review_not_authenticated(self):
        self.assertEqual(validate_candidate_review_structure(
            dict(reviewer="reviewer", decision="APPROVED", evidence="synthetic"),
            ["executor"]), "STRUCTURE_CHECKED_NOT_AUTHENTICATED")

    def test_self_review_rejected(self):
        with self.assertRaisesRegex(ValueError, "REVIEWER_NOT_INDEPENDENT"):
            validate_candidate_review_structure(
                dict(reviewer=" EXECUTOR ", decision="APPROVED", evidence="synthetic"),
                ["executor"])

    def test_invalid_review_decision(self):
        with self.assertRaisesRegex(ValueError, "INVALID_REVIEW_DECISION"):
            validate_candidate_review_structure(
                dict(reviewer="reviewer", decision="UNKNOWN", evidence="synthetic"),
                ["executor"])

    def test_restore_requires_full_commit(self):
        with self.assertRaisesRegex(ValueError, "FULL_COMMIT_REQUIRED"):
            candidate_restore_snapshot(self.root, "HEAD")
