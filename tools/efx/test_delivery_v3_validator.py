import hashlib
import tempfile
import unittest
from pathlib import Path

from tools.efx.efx_delivery_v3_validator import (
    SECTION_IDS, SECTION_TITLES, known_exec_ids, validate_document,
)

EXEC = "EXEC-000071"
CRITERIA = [f"CHK-{i:02d}" for i in range(1, 14)]


def fixture(root: Path):
    artifact = root / "artifact.txt"
    artifact.write_text("candidate code artifact\n", encoding="utf-8")
    sha = hashlib.sha256(artifact.read_bytes()).hexdigest()
    descriptions = {cid: f"Canonical description for {cid}" for cid in CRITERIA}
    evidence = {"id": "E-ART-01", "kind": "repo_file", "path": "artifact.txt", "sha256": sha}
    section_rows = [
        {"id": sid, "title": SECTION_TITLES[sid], "applicability": "APPLICABLE",
         "content": f"This is substantive implementation planning content for section {sid}."}
        for sid in SECTION_IDS
    ]
    criterion_rows = [
        {"id": cid, "canonical_description": descriptions[cid],
         "acceptance": f"Measurable acceptance for {cid}", "activity_refs": ["ACT-01"],
         "test_refs": ["T-01"], "evidence_refs": ["E-ART-01"]}
        for cid in CRITERIA
    ]
    delivery = {
        "version": "3.0.0", "status": "PENDING", "sections": section_rows, "criteria": criterion_rows,
        "activities": [{"id": "ACT-01", "owner_exec": EXEC, "requirement_refs": ["REQ-01"],
                        "criterion_refs": CRITERIA, "artifact_refs": ["artifact.txt"],
                        "test_refs": ["T-01"]}],
        "requirements": [{"id": "REQ-01", "source": "Master Plan requirement R-1",
                           "applicability": "APPLICABLE", "criterion_refs": CRITERIA,
                           "evidence_refs": ["E-ART-01"]}],
        "artifacts": [{"path": "artifact.txt", "action": "CREATE", "primary_exec": EXEC,
                        "activity_ref": "ACT-01", "consumer_execs": [], "sha256": sha,
                        "criterion_refs": CRITERIA}],
        "tests": [{"id": "T-01", "command": "python -m unittest", "expected": "All checks pass",
                   "observed": "All checks pass", "result": "PASS", "commit_sha": "a" * 40,
                   "criterion_refs": CRITERIA, "evidence_refs": ["E-ART-01"]}],
        "evidence": [evidence],
        "claims": [{"id": "CL-01", "statement": "The candidate artifact is present with a reproducible checksum.",
                    "evidence_refs": ["E-ART-01"]}],
        "dependencies": [],
        "certification": {"status": "NOT_ISSUED", "authorized": False},
    }
    body = "\n\n".join(
        f"## {sid} — Required section\n\nSubstantive documented content for the corresponding section {sid}."
        for sid in SECTION_IDS
    )
    document = {"exec": EXEC, "candidate_delivery_v3": delivery}
    changed = {"artifact.txt": {"status": "A", "old_path": None}}
    return document, body, changed, descriptions


class DeliveryV3ValidatorTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.document, self.body, self.changed, self.descriptions = fixture(self.root)

    def tearDown(self):
        self.temp.cleanup()

    def validate(self, ci_lookup=None):
        return validate_document(self.document, self.body, self.root, EXEC, self.changed,
                                 self.descriptions, {EXEC}, ci_lookup)

    def codes(self, result, collection="holds"):
        return {item["code"] for item in result[collection]}

    def test_known_exec_ids_ignore_textual_mentions(self):
        ledger = {
            "entries": [{"id": EXEC, "description": "Canonical EXEC record"}],
            "notes": ["EXEC-000222 appears only as prose"],
            "reference": {"text": "EXEC-000333"},
        }
        self.assertEqual(known_exec_ids(ledger), {EXEC})

    def test_complete_candidate_is_pass_candidate_not_certified(self):
        result = self.validate()
        self.assertEqual(result["status"], "PASS_CANDIDATE")
        self.assertFalse(result["certified"])
        self.assertFalse(result["formal_closure"])
        self.assertFalse(result["canonical_writeback"])
        self.assertFalse(result["publication_authorized"])

    def test_legacy_dossier_holds_without_invented_diff_or_certificate_errors(self):
        del self.document["candidate_delivery_v3"]
        result = self.validate()
        self.assertEqual(result["status"], "HOLD")
        self.assertIn("V3_CONTRACT_MISSING", self.codes(result))
        self.assertEqual(result["errors"], [])

    def test_missing_section_holds(self):
        self.document["candidate_delivery_v3"]["sections"].pop()
        result = self.validate()
        self.assertEqual(result["status"], "FAIL")
        self.assertIn("SCHEMA_ARRAY_LENGTH", self.codes(result, "errors"))
        self.assertIn("MISSING_SECTIONS", self.codes(result))

    def test_placeholder_content_holds(self):
        self.document["candidate_delivery_v3"]["sections"][0]["content"] = "TODO"
        result = self.validate()
        self.assertIn("SECTION_CONTENT_INSUFFICIENT", self.codes(result))

    def test_not_applicable_without_reason_holds(self):
        section = self.document["candidate_delivery_v3"]["sections"][0]
        section["applicability"] = "NOT_APPLICABLE"
        section["na_rationale"] = "N/A"
        result = self.validate()
        self.assertIn("N_A_WITHOUT_RATIONALE", self.codes(result))

    def test_pr_body_must_have_all_32_real_sections(self):
        self.body = self.body.replace("## D32", "### Appendix D32", 1)
        result = self.validate()
        self.assertIn("PR_BODY_SECTIONS_MISSING", self.codes(result))

    def test_criterion_drift_is_error(self):
        self.document["candidate_delivery_v3"]["criteria"][0]["canonical_description"] = "Changed meaning"
        result = self.validate()
        self.assertIn("CANONICAL_CRITERION_DRIFT", self.codes(result, "errors"))

    def test_unreferenced_claim_evidence_holds(self):
        self.document["candidate_delivery_v3"]["claims"][0]["evidence_refs"] = []
        result = self.validate()
        self.assertIn("CLAIM_WITHOUT_EVIDENCE", self.codes(result))

    def test_hash_mismatch_fails(self):
        self.document["candidate_delivery_v3"]["artifacts"][0]["sha256"] = "0" * 64
        result = self.validate()
        self.assertIn("ARTIFACT_SHA256_MISMATCH", self.codes(result, "errors"))

    def test_every_changed_path_must_be_in_inventory(self):
        self.changed["extra.txt"] = {"status": "A", "old_path": None}
        result = self.validate()
        self.assertIn("PR_DIFF_NOT_FULLY_INVENTORIED", self.codes(result, "errors"))

    def test_diff_action_must_match_manifest(self):
        self.document["candidate_delivery_v3"]["artifacts"][0]["action"] = "UPDATE"
        result = self.validate()
        self.assertIn("ARTIFACT_ACTION_DIFF_MISMATCH", self.codes(result, "errors"))

    def test_certificate_cannot_be_issued_by_candidate_validator(self):
        self.document["candidate_delivery_v3"]["certification"] = {"status": "ISSUED", "authorized": True}
        result = self.validate()
        self.assertIn("CERTIFICATION_GUARD_VIOLATION", self.codes(result, "errors"))

    def test_ci_evidence_requires_independent_lookup(self):
        self.document["candidate_delivery_v3"]["evidence"].append(
            {"id": "E-CI", "kind": "github_actions", "run_id": "123", "commit_sha": "a" * 40,
             "job": "required-job", "conclusion": "success"}
        )
        result = self.validate()
        self.assertIn("CI_REQUIRES_INDEPENDENT_LOOKUP", self.codes(result))

    def test_ci_run_sha_and_job_are_cross_checked(self):
        self.document["candidate_delivery_v3"]["evidence"].append(
            {"id": "E-CI", "kind": "github_actions", "run_id": "123", "commit_sha": "a" * 40,
             "job": "required-job", "conclusion": "success"}
        )
        result = self.validate(lambda _: {"headSha": "b" * 40, "jobs": [{"name": "required-job", "conclusion": "failure"}]})
        self.assertIn("CI_SHA_MISMATCH", self.codes(result, "errors"))
        self.assertIn("CI_JOB_RESULT_MISMATCH", self.codes(result, "errors"))

    def test_unsatisfied_dependency_holds(self):
        self.document["candidate_delivery_v3"]["dependencies"] = [
            {"exec": "EXEC-000065", "status": "PENDING"}
        ]
        result = self.validate()
        self.assertIn("DEPENDENCY_NOT_SATISFIED", self.codes(result))
        self.assertIn("DEPENDENCY_NOT_PROVEN_IN_LEDGER", self.codes(result))

    def test_activity_and_criterion_links_must_be_bidirectional(self):
        self.document["candidate_delivery_v3"]["criteria"][0]["activity_refs"] = ["ACT-MISSING"]
        result = self.validate()
        self.assertIn("CRITERION_UNKNOWN_ACTIVITIES", self.codes(result, "errors"))

    def test_malformed_reference_type_fails_closed_without_exception(self):
        self.document["candidate_delivery_v3"]["activities"][0]["criterion_refs"] = "CHK-01"
        result = self.validate()
        self.assertIn("REFERENCE_LIST_INVALID", self.codes(result, "errors"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
