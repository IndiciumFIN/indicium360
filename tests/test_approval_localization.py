"""Regression coverage for bilingual approval states."""
import unittest
from validators.validate_registers import validate

class ApprovalLocalizationTests(unittest.TestCase):
    def check(self, human, approval):
        inventory = {"commit":"source","entries":[{"path":"a","sha":"blob","type":"blob"}]}
        status = {"source_commit":"source","stages":["human_approval"],"artifacts":[{"path":"a","blob_sha":"blob","pilot_ref":"p","semantic_candidate":"type","stages":{"human_approval":human}}]}
        pilots = {"source_commit":"source","pilots":[{"id":"p","type":"type","source_count":1,"approval":approval}]}
        return validate(inventory,status,pilots)

    def test_pending_legacy_and_portuguese(self):
        for human in ("PENDING","PENDENTE"):
            for approval in ("PENDING","PENDENTE"):
                with self.subTest(human=human,approval=approval):
                    self.assertEqual(self.check(human,approval),[])

    def test_unauthorized_completion(self):
        for human in ("DONE","CONCLUIDO","HOMOLOGADO","APPROVED","UNKNOWN",None):
            with self.subTest(human=human):
                self.assertIn("APPROVAL_NOT_SUPPORTED:a",self.check(human,"PENDENTE"))

    def test_unauthorized_pilot_approval(self):
        for approval in ("APPROVED","HOMOLOGADO","CONCLUIDO"):
            with self.subTest(approval=approval):
                self.assertIn("APPROVAL_NOT_SUPPORTED:p",self.check("PENDENTE",approval))

    def test_invalid_stage_vocabulary(self):
        for value in ("UNKNOWN", "", None, 42):
            with self.subTest(value=value):
                self.assertIn("INVALID_STAGE_STATE:a:human_approval", self.check(value,"PENDENTE"))

    def test_known_but_unauthorized_stage(self):
        for value in ("CANDIDATO","PARCIAL"):
            with self.subTest(value=value):
                errors = self.check(value,"PENDENTE")
                self.assertNotIn("INVALID_STAGE_STATE:a:human_approval",errors)
                self.assertIn("STAGE_STATE_NOT_ALLOWED:a:human_approval",errors)
                self.assertIn("APPROVAL_NOT_SUPPORTED:a",errors)

    def test_contextual_stage_domains(self):
        from validators.validate_registers import STAGE_ALLOWED
        for stage, forbidden in (("classification","PARCIAL"),("pilot_mapping","PARCIAL"),("technical_completion","CANDIDATO")):
            with self.subTest(stage=stage):
                self.assertNotIn(forbidden, STAGE_ALLOWED[stage])
                self.assertIn("PENDENTE", STAGE_ALLOWED[stage])
                self.assertIn("CONCLUIDO", STAGE_ALLOWED[stage])

    def test_remaining_contextual_domains(self):
        from validators.validate_registers import STAGE_ALLOWED
        for stage in ("content_review","contract_validation"):
            with self.subTest(stage=stage):
                self.assertNotIn("CANDIDATO", STAGE_ALLOWED[stage])
                self.assertNotIn("CANDIDATE", STAGE_ALLOWED[stage])
                self.assertIn("PARCIAL", STAGE_ALLOWED[stage])
        self.assertIn("CANDIDATO", STAGE_ALLOWED["normative_mapping"])
        self.assertEqual(len(STAGE_ALLOWED), 8)

    def test_completion_transition(self):
        from validators.validate_registers import validate_transitions
        def snapshot(value, blob="blob"):
            return {"artifacts":[{"path":"a","blob_sha":blob,"stages":{"inventory":value}}]}
        for value in ("DONE","CONCLUIDO"):
            self.assertEqual(validate_transitions(snapshot("DONE"),snapshot(value)),[])
        for value in ("PENDENTE","PARCIAL","CANDIDATO"):
            self.assertIn("COMPLETION_REGRESSION:a:inventory",validate_transitions(snapshot("DONE"),snapshot(value)))
        self.assertEqual(validate_transitions(snapshot("DONE"),snapshot("PENDENTE","new")),[])

    def test_unknown_historical_state(self):
        from validators.validate_registers import validate_transitions
        def snapshot(value):
            return {"artifacts":[{"path":"a","blob_sha":"blob","stages":{"inventory":value}}]}
        for before, after in (("UNKNOWN","DONE"),("DONE","UNKNOWN"),(None,"DONE"),("DONE",42)):
            with self.subTest(before=before,after=after):
                self.assertIn("INVALID_TRANSITION_STATE:a:inventory",validate_transitions(snapshot(before),snapshot(after)))
