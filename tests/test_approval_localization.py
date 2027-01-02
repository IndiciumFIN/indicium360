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
        for human in ("DONE","CONCLUIDO","HOMOLOGADO","APPROVED","UNKNOWN",None,[],{}):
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

    def test_authorized_human_approval_reopening_is_traceable_and_narrow(self):
        from copy import deepcopy
        from validators.validate_registers import validate_transitions

        previous = {"artifacts":[{"path":"a","blob_sha":"a"*40,"stages":{"human_approval":"DONE"}}]}
        current = {"artifacts":[{"path":"a","blob_sha":"a"*40,"stages":{"human_approval":"PENDING"}}]}
        decision = {
            "id":"DEC-EFX-CI-417-APPROVAL-REOPEN-001",
            "type":"CORRECTIVE_REOPENING",
            "approved":True,
            "authorized_by":"human requester",
            "authorization_source":"Explicit user authorization in this task.",
            "reason":"Reopen an unsupported human approval for validation; do not infer approval.",
            "evidence":{
                "kind":"GITHUB_ACTIONS_RUN",
                "run_id":"53303090838",
                "url":"https://github.com/IndiciumFIN/indicium360/actions/runs/53303090838",
                "base_commit":"b"*40,
                "head_commit":"c"*40,
                "error_code":"COMPLETION_REGRESSION",
            },
            "transitions":[{
                "path":"a","blob_sha":"a"*40,"stage":"human_approval",
                "previous_state":"DONE","current_state":"PENDING",
            }],
        }
        record = {"version":"0.1.0","decisions":[decision]}

        self.assertIn("COMPLETION_REGRESSION:a:human_approval",
                      validate_transitions(previous,current))
        self.assertEqual(validate_transitions(previous,current,record),[])

        extra_regression = {
            "artifacts":[{
                "path":"a","blob_sha":"a"*40,
                "stages":{"human_approval":"PENDING","technical_completion":"PENDING"},
            }]
        }
        prior_with_technical_completion = {
            "artifacts":[{
                "path":"a","blob_sha":"a"*40,
                "stages":{"human_approval":"DONE","technical_completion":"DONE"},
            }]
        }
        self.assertIn("COMPLETION_REGRESSION:a:technical_completion",
                      validate_transitions(prior_with_technical_completion,extra_regression,record))

        missing_evidence = deepcopy(record)
        del missing_evidence["decisions"][0]["evidence"]
        self.assertIn("INVALID_TRANSITION_CORRECTION_METADATA:DEC-EFX-CI-417-APPROVAL-REOPEN-001",
                      validate_transitions(previous,current,missing_evidence))

        wrong_stage = deepcopy(record)
        wrong_stage["decisions"][0]["transitions"][0]["stage"] = "inventory"
        errors = validate_transitions(previous,current,wrong_stage)
        self.assertIn("INVALID_TRANSITION_CORRECTION_ROW:DEC-EFX-CI-417-APPROVAL-REOPEN-001",errors)
        self.assertIn("COMPLETION_REGRESSION:a:human_approval",errors)

        wrong_target = deepcopy(record)
        wrong_target["decisions"][0]["transitions"][0]["current_state"] = "PARCIAL"
        self.assertIn("COMPLETION_REGRESSION:a:human_approval",
                      validate_transitions(previous,current,wrong_target))

        missing_previous = deepcopy(record)
        del missing_previous["decisions"][0]["transitions"][0]["previous_state"]
        self.assertIn("INVALID_TRANSITION_CORRECTION_ROW:DEC-EFX-CI-417-APPROVAL-REOPEN-001",
                      validate_transitions(previous,current,missing_previous))

        wrong_identity = deepcopy(record)
        wrong_identity["decisions"][0]["transitions"][0]["blob_sha"] = "d"*40
        self.assertIn("COMPLETION_REGRESSION:a:human_approval",
                      validate_transitions(previous,current,wrong_identity))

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
