"""Regression coverage for bilingual approval states."""
import unittest
from validators.validate_registers import validate

class ApprovalLocalizationTests(unittest.TestCase):
    def check(self, human, approval):
        inventory = {"commit":"a"*40,"entries":[{"path":"a","sha":"b"*40,"type":"blob"}]}
        status = {"source_commit":"a"*40,"stages":["human_approval"],"artifacts":[{"path":"a","blob_sha":"b"*40,"pilot_ref":"p","semantic_candidate":"type","stages":{"human_approval":human}}]}
        pilots = {"source_commit":"a"*40,"pilots":[{"id":"p","type":"type","source_count":1,"approval":approval}]}
        return validate(inventory,status,pilots)

    def test_pending_legacy_and_portuguese(self):
        for human in ("PENDING","PENDENTE"):
            for approval in ("PENDING","PENDENTE"):
                with self.subTest(human=human,approval=approval):
                    self.assertEqual(self.check(human,approval),[])

    def test_unauthorized_completion(self):
        for human in ("HOMOLOGADO","APPROVED","UNKNOWN",None,[],{}):
            with self.subTest(human=human):
                self.assertIn("APPROVAL_NOT_SUPPORTED:a",self.check(human,"PENDENTE"))

    def test_authorized_human_completion(self):
        for human in ("DONE","CONCLUIDO"):
            with self.subTest(human=human):
                self.assertEqual(self.check(human,"PENDENTE"),[])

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


    def test_malformed_register_rows(self):
        inventory = {"commit":"a"*40,"entries":[{"path":"a","sha":"b"*40,"type":"blob"}]}
        status = {"source_commit":"a"*40,"stages":["human_approval"],"artifacts":[{"path":"a","blob_sha":"b"*40,"pilot_ref":"p","semantic_candidate":"type","stages":{"human_approval":"PENDENTE"}}]}
        pilots = {"source_commit":"a"*40,"pilots":[{"id":"p","type":"type","source_count":1,"approval":"PENDENTE"}]}
        from copy import deepcopy
        for target, field, value, expected in (
            ("inventory","entries",[None],"INVALID_INVENTORY_ROW"),
            ("status","stages",["human_approval","human_approval"],"INVALID_STATUS_STAGES"),
            ("status","artifacts",[{"path":"a"}],"INVALID_ARTIFACT_ROW"),
            ("pilots","pilots",[{"id":"p"}],"INVALID_PILOT_ROW"),
            ("pilots","pilots",[{"id":"p","type":"type","source_count":True,"approval":"PENDENTE"}],"INVALID_PILOT_ROW"),
        ):
            with self.subTest(target=target,field=field,value=value):
                data = deepcopy({"inventory":inventory,"status":status,"pilots":pilots})
                data[target][field] = value
                self.assertIn(expected,validate(data["inventory"],data["status"],data["pilots"]))
        for path in ("a\x00b","../a","/a","a//b"):
            with self.subTest(path=path):
                data = deepcopy(inventory)
                data["entries"][0]["path"] = path
                self.assertIn("INVALID_INVENTORY_PATH:"+path,validate(data,status,pilots))

    def test_malformed_transition_registers(self):
        from validators.validate_registers import validate_transitions
        row = {"path":"a","blob_sha":"blob","stages":{"inventory":"DONE"}}
        valid = {"artifacts":[row]}
        for bad, code in ((None,"INVALID_TRANSITION_REGISTER"),({"artifacts":[None]},"INVALID_TRANSITION_ROW"),({"artifacts":[row,row]},"DUPLICATE_TRANSITION_IDENTITY")):
            with self.subTest(bad=bad):
                self.assertIn(code+":PREVIOUS",validate_transitions(bad,valid))
                self.assertIn(code+":CURRENT",validate_transitions(valid,bad))
