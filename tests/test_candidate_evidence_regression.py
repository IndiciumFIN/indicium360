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

    def test_empty_case_inventory_cannot_pass(self):
        with self.assertRaisesRegex(ValueError, "COVERAGE_MISMATCH"):
            validate_functional_evidence_batch([], [], self.root)

    def test_duplicate_expected_case_cannot_pass(self):
        with self.assertRaisesRegex(ValueError, "COVERAGE_MISMATCH"):
            validate_functional_evidence_batch(["CASE-1", "CASE-1"], [self.row], self.root)

    def test_blank_case_identity_cannot_pass(self):
        with self.assertRaisesRegex(ValueError, "COVERAGE_MISMATCH"):
            validate_functional_evidence_batch([" "], [dict(self.row, id=" ")], self.root)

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


class CandidateIntegrationTests(unittest.TestCase):
    def test_templates_are_unique_and_unfilled(self):
        from tools.execution.orchestrator import candidate_activity_templates
        result = candidate_activity_templates()
        rows = result["templates"]
        self.assertEqual(len(rows), 27)
        self.assertEqual(len({row["activity_id"] for row in rows}), 27)
        self.assertEqual(result["status"], "TEMPLATES_ONLY_NOT_EVIDENCE")
        for row in rows:
            self.assertTrue(row["criterion"])
            self.assertEqual(row["status"], "PENDING")
            self.assertEqual(row["evidence"], [])
            for key in ("executor", "reviewer", "decision"):
                self.assertIsNone(row[key])

    def test_compatibility_pending_gates_do_not_certify(self):
        from unittest.mock import patch
        import json
        from tools.execution.orchestrator import candidate_compatibility
        rows = [{"Gate": "G2", "Status": "PENDENTE", "Aprovação": None, "Evidência": None},
                {"Gate": "G3", "Status": "APROVADO", "Aprovação": "review", "Evidência": None}]
        with patch("tools.execution.orchestrator.subprocess.check_output",
                   return_value=json.dumps(rows).encode()) as call:
            result = candidate_compatibility()
        self.assertEqual(result["rows"], [])
        self.assertEqual(result["approved_gates"], [])
        self.assertEqual(result["status"], "HOLD_NO_APPROVED_FUNCTIONAL_GATE")
        self.assertEqual(call.call_count, 1)

    def test_compatibility_duplicate_gate_rejected(self):
        from unittest.mock import patch
        from tools.execution.orchestrator import candidate_compatibility
        with patch("tools.execution.orchestrator.subprocess.check_output",
                   return_value=b'[{"Gate":"G2"},{"Gate":"G2"}]'):
            with self.assertRaisesRegex(ValueError, "Duplicate gate"):
                candidate_compatibility()

    def test_projection_contract_on_pinned_source(self):
        from tools.execution.orchestrator import candidate_projections
        result = candidate_projections()
        self.assertEqual(result["core"], 38)
        self.assertEqual(result["modes"], 3)
        self.assertEqual(result["status"], "CANDIDATE_CHECK_PASS_NOT_CERTIFIED")


class ReconciliationRegressionTests(unittest.TestCase):
    def test_reconciliation_is_idempotent(self):
        import json
        from tools.execution.orchestrator import REGISTER_POINTERS, register_candidates, validate_register_candidate
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for path, keys in REGISTER_POINTERS:
                obj = {"remaining": {"declared": 34, "open_by_status": 30, "delta": 4, "resolution": "EXEC-000073"}}
                for key in reversed(keys):
                    obj = {key: obj}
                target = root / path
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(json.dumps(obj), encoding="utf-8")
            diagnostics = {"status_counts": {"PARCIAL": 14, "PLANEJADO": 24, "MERGED": 13},
                           "open_by_status": 38, "declared_remaining": 42}
            ledger = {"version": "0.135.0"}
            first = register_candidates(root, ledger, {}, diagnostics)
            for proposal in first:
                target = root / proposal["path"]
                result = validate_register_candidate(target.read_bytes(), proposal)
                target.write_text(json.dumps(result), encoding="utf-8")
            second = register_candidates(root, ledger, {}, diagnostics)
            self.assertTrue(all(not p["operations"] for p in second))

    def test_remaining_metadata_and_arithmetic_guard(self):
        import json
        from tools.execution.orchestrator import REGISTER_POINTERS, validate_register_candidate, digest_bytes
        path, keys = REGISTER_POINTERS[2]
        old = {"declared": 42, "open_by_status": 38, "delta": 4, "resolution": "EXEC-000073"}
        obj = {"remaining": old}
        for key in reversed(keys):
            obj = {key: obj}
        raw = json.dumps(obj).encode()
        pointer = "/" + "/".join(keys) + "/remaining"
        for new, error in [(dict(old, resolution="other"), "UNAUTHORIZED_REMAINING_METADATA"),
                           (dict(old, delta=0), "INVALID_REMAINING_COUNTERS"),
                           (dict(old, declared=True), "INVALID_REMAINING_COUNTERS")]:
            proposal = {"path": path, "input_sha256": digest_bytes(raw), "operations": [
                {"op": "test", "path": pointer, "value": old},
                {"op": "replace", "path": pointer, "value": new}]}
            with self.assertRaisesRegex(ValueError, error):
                validate_register_candidate(raw, proposal)


class BranchInventoryTests(unittest.TestCase):
    def test_full_occurrence_classification(self):
        from unittest.mock import patch
        from tools.execution.orchestrator import branch_inventory
        plan = {"items": [{"id": "EXEC-000069", "implementation_checkpoint":
                {"branch_census": {"heads": {"main": "a", "other": "b"}}}}]}
        main = b"100644 blob 111\tcommon\x00100644 blob 222\tchanged\x00"
        other = b"100644 blob 111\tcommon\x00100644 blob 333\tchanged\x00100644 blob 444\texclusive\x00"
        with patch("tools.execution.orchestrator.subprocess.check_output", side_effect=["a", main, other, "", "<111\n>222\n"]):
            result = branch_inventory({}, plan)
        self.assertEqual(result["counts"], {"ChuchuBeleza": 2, "other": 3})
        self.assertEqual(len(result["occurrences"]), 5)
        self.assertEqual(result["histories"]["other"], {"target_only": ["111"], "branch_only": ["222"]})
        self.assertEqual({x["path"]: x["disposition"] for x in result["occurrences"] if x["branch"] == "other"},
                         {"common": "DUPLICATE_CANDIDATE", "changed": "HOLD_DIVERGENT", "exclusive": "HOLD_EXCLUSIVE"})

    def test_missing_main_never_classifies_exclusive(self):
        from unittest.mock import patch
        import subprocess
        from tools.execution.orchestrator import branch_inventory
        plan = {"items": [{"id": "EXEC-000069", "implementation_checkpoint":
                {"branch_census": {"heads": {"main": "a", "other": "b"}}}}]}
        with patch("tools.execution.orchestrator.subprocess.check_output",
                   side_effect=["a", subprocess.CalledProcessError(1, "git"), b"100644 blob 111\tfile\x00"]):
            result = branch_inventory({}, plan)
        self.assertEqual(result["status"], "HOLD_MISSING_TREE")
        self.assertEqual(result["occurrences"][0]["disposition"], "HOLD_TARGET_UNAVAILABLE")
