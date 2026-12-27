import copy
import unittest
from validators.validate_registers import validate_execution_closure

def fixture():
    return {"entries": [{"id": f"EXEC-{n:06d}", "status": "PLANEJADO",
        "formal_closure_check": {"status": "PENDENTE_VALIDACAO", "criteria": [
            {"id": f"CHK-{i:02d}", "status": "PENDENTE", "evidence": []}
            for i in range(1,14)]}} for n in range(1,63)]}

class ExecutionClosureTests(unittest.TestCase):
    def test_pending_is_valid(self):
        self.assertEqual(validate_execution_closure(fixture()), [])
    def test_missing_execution(self):
        d=fixture(); d["entries"].pop()
        self.assertIn("MISSING_BASELINE_EXECUTION", validate_execution_closure(d))
    def test_missing_check(self):
        d=fixture(); del d["entries"][0]["formal_closure_check"]
        self.assertIn("MISSING_CLOSURE_CHECK:EXEC-000001", validate_execution_closure(d))
    def test_missing_criterion(self):
        d=fixture(); d["entries"][0]["formal_closure_check"]["criteria"].pop()
        self.assertIn("INVALID_CRITERIA_COVERAGE:EXEC-000001", validate_execution_closure(d))
    def test_premature_closure(self):
        d=fixture(); d["entries"][0]["status"]="CONCLUIDO"
        self.assertIn("PREMATURE_EXECUTION_CLOSURE:EXEC-000001", validate_execution_closure(d))
    def test_missing_evidence(self):
        d=fixture(); d["entries"][0]["formal_closure_check"]["criteria"][0]["status"]="APROVADO"
        self.assertIn("MISSING_CRITERION_EVIDENCE:EXEC-000001:CHK-01", validate_execution_closure(d))
    def test_na_without_justification(self):
        d=fixture(); d["entries"][0]["formal_closure_check"]["criteria"][0]["status"]="NAO_APLICAVEL"
        self.assertIn("MISSING_NA_JUSTIFICATION:EXEC-000001:CHK-01", validate_execution_closure(d))
    def test_duplicate_execution(self):
        d=fixture(); d["entries"].append(copy.deepcopy(d["entries"][0]))
        self.assertIn("DUPLICATE_EXECUTION", validate_execution_closure(d))
    def test_formal_closure_pending(self):
        d=fixture(); d["entries"][0]["formal_closure_check"]["status"]="CONCLUIDO"
        self.assertIn("PREMATURE_FORMAL_CLOSURE:EXEC-000001", validate_execution_closure(d))

    def test_historical_plan_snapshots(self):
        d=fixture()
        planned=d["entries"][50:]
        d["entries"]=d["entries"][:50]
        d["entries"][0]["completion_plan"]={"items":[{"id":p["id"]} for p in planned]}
        d["entries"][-1]["completion_plan"]={"items":planned}
        self.assertEqual(validate_execution_closure(d), [])
    def test_duplicate_active_plan(self):
        d=fixture()
        planned=d["entries"][50:]
        d["entries"]=d["entries"][:50]
        d["entries"][-1]["completion_plan"]={"items":planned+[copy.deepcopy(planned[0])]}
        self.assertIn("DUPLICATE_ACTIVE_PLAN_EXECUTION", validate_execution_closure(d))

    def test_ledger_order(self):
        d=fixture()
        d["entries"][0], d["entries"][1] = d["entries"][1], d["entries"][0]
        self.assertIn("EXECUTION_LEDGER_ORDER", validate_execution_closure(d))
    def test_invalid_execution_identity(self):
        d=fixture()
        d["entries"][0]["id"]="EXEC-1"
        self.assertIn("INVALID_EXECUTION_ID", validate_execution_closure(d))

    def test_evidence_digest(self):
        import hashlib
        import tempfile
        from pathlib import Path
        from validators.validate_registers import validate_evidence_reference
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/"proof.txt").write_bytes(b"proof")
            digest=hashlib.sha256(b"proof").hexdigest()
            ref="file:proof.txt#sha256:"+digest
            self.assertTrue(validate_evidence_reference(ref, root))
            (root/"proof.txt").write_bytes(b"changed")
            self.assertFalse(validate_evidence_reference(ref, root))
    def test_evidence_missing_or_escape(self):
        import tempfile
        from pathlib import Path
        from validators.validate_registers import validate_evidence_reference
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            for ref in ["plain text", "file:missing#sha256:"+"0"*64,
                        "file:../outside#sha256:"+"0"*64]:
                self.assertFalse(validate_evidence_reference(ref, root))
    def test_approved_criterion_requires_verified_reference(self):
        import tempfile
        from pathlib import Path
        d=fixture()
        c=d["entries"][0]["formal_closure_check"]["criteria"][0]
        c.update(status="APROVADO", evidence=["unverified claim"])
        with tempfile.TemporaryDirectory() as tmp:
            self.assertIn("UNVERIFIED_CRITERION_EVIDENCE:EXEC-000001:CHK-01",
                          validate_execution_closure(d, Path(tmp)))

    def test_open_subactivity_blocks_closed_parent(self):
        from validators.validate_registers import validate_execution_hierarchy
        plan=[{"id":"EXEC-000050","subactivities":[{"id":"EXEC-000050-A01","status":"PENDENTE"}]}]
        rows=[{"id":"EXEC-000050","formal_closure_check":{"status":"CONCLUIDO"}}]
        self.assertIn("OPEN_SUBACTIVITY:EXEC-000050-A01",validate_execution_hierarchy(plan,rows))
    def test_nested_subactivity_blocks_closed_parent(self):
        from validators.validate_registers import validate_execution_hierarchy
        plan=[{"id":"EXEC-000050","subactivities":[{"id":"EXEC-000050-A01","status":"CONCLUIDO","evidence":["proof"],"remaining_activities":[{"id":"EXEC-000050-A01-T01","status":"PENDENTE"}]}]}]
        self.assertIn("OPEN_SUBACTIVITY:EXEC-000050-A01-T01",validate_execution_hierarchy(plan,[]))
    def test_subactivity_identity_and_evidence(self):
        from validators.validate_registers import validate_execution_hierarchy
        child={"id":"EXEC-000050-A01","status":"CONCLUIDO"}
        plan=[{"id":"EXEC-000050","subactivities":[child,child,{"id":"WRONG","status":"PENDENTE"}]}]
        errors=validate_execution_hierarchy(plan,[])
        self.assertIn("DUPLICATE_SUBACTIVITY:EXEC-000050-A01",errors)
        self.assertIn("MISSING_SUBACTIVITY_EVIDENCE:EXEC-000050-A01",errors)
        self.assertIn("INVALID_SUBACTIVITY_ID:WRONG",errors)
    def test_pending_hierarchy_is_valid(self):
        from validators.validate_registers import validate_execution_hierarchy
        plan=[{"id":"EXEC-000050","subactivities":[{"id":"EXEC-000050-A01","status":"PARCIAL","remaining_activities":[{"id":"EXEC-000050-A01-T01","status":"PENDENTE"}]}]}]
        self.assertEqual(validate_execution_hierarchy(plan,[]),[])

    def test_audit_missing_blocks_closure(self):
        from validators.validate_registers import validate_audit_opinion
        row=fixture()["entries"][0]
        row["formal_closure_check"]["status"]="CONCLUIDO"
        self.assertIn("MISSING_AUDIT_OPINION:EXEC-000001",validate_audit_opinion(row))
    def test_audit_conflict_and_coverage(self):
        from validators.validate_registers import validate_audit_opinion
        row=fixture()["entries"][0]
        row["formal_closure_check"]["audit_opinion"]={"execution_id":row["id"],"contract_version":"0.1.0","audited_commit":"a"*40,"executor_id":"same","auditor_id":"same","criterion_ids":[],"result":"HOLD"}
        errors=validate_audit_opinion(row)
        self.assertIn("AUDIT_ROLE_CONFLICT:EXEC-000001",errors)
        self.assertIn("AUDIT_COVERAGE_MISMATCH:EXEC-000001",errors)
    def test_audit_pass_cannot_bypass_provenance(self):
        from validators.validate_registers import validate_audit_opinion
        row=fixture()["entries"][0]
        check=row["formal_closure_check"]
        check["status"]="CONCLUIDO"
        check["audit_opinion"]={"execution_id":row["id"],"contract_version":"0.1.0","audited_commit":"a"*40,"executor_id":"executor","auditor_id":"auditor","criterion_ids":[c["id"] for c in check["criteria"]],"result":"PASS","evidence_refs":["proof"],"blocking_findings":[]}
        self.assertEqual(validate_audit_opinion(row), [
            "AUDIT_EVIDENCE_UNVERIFIED:EXEC-000001",
            "AUDIT_PROVENANCE_GATE_NOT_IMPLEMENTED:EXEC-000001"])

    def test_preliminary_manifest_integrity(self):
        import hashlib
        from validators.validate_registers import validate_preliminary_manifest
        raw=b'{"status":"PASS_CANDIDATE_RECONCILIATION","errors":[],"approval":"NOT_INFERRED"}'
        m={"commit":"a"*40,"run_id":"1","run_attempt":"1","kind":"PRELIMINARY_NOT_INDEPENDENT","sha256":hashlib.sha256(raw).hexdigest()}
        self.assertTrue(validate_preliminary_manifest(m,raw,"a"*40,"1","1"))
        for altered in [raw+b" ",b"invalid"]:
            self.assertFalse(validate_preliminary_manifest(m,altered,"a"*40,"1","1"))
        for commit,run,attempt in [("b"*40,"1","1"),("a"*40,"2","1"),("a"*40,"1","2")]:
            self.assertFalse(validate_preliminary_manifest(m,raw,commit,run,attempt))
    def test_preliminary_manifest_rejects_false_approval(self):
        import hashlib
        from validators.validate_registers import validate_preliminary_manifest
        for raw in [b'{"status":"PASS_CANDIDATE_RECONCILIATION","errors":["failure"],"approval":"NOT_INFERRED"}',b'{"status":"PASS_CANDIDATE_RECONCILIATION","errors":[],"approval":"APPROVED"}',b'[]',b'invalid']:
            m={"commit":"a"*40,"run_id":"1","run_attempt":"1","kind":"PRELIMINARY_NOT_INDEPENDENT","sha256":hashlib.sha256(raw).hexdigest()}
            self.assertFalse(validate_preliminary_manifest(m,raw,"a"*40,"1","1"))

    def test_historical_ids_have_no_closure_bypass(self):
        for n in (47,48,49):
            with self.subTest(execution=n):
                d=fixture()
                d["entries"][n-1]["status"]="CONCLUIDO"
                self.assertIn(f"PREMATURE_EXECUTION_CLOSURE:EXEC-{n:06d}",validate_execution_closure(d))

    def test_active_plan_status_reconciliation(self):
        d=fixture()
        d["entries"][-1]["completion_plan"]={"items":[{"id":"EXEC-000047","status":"CONCLUIDO"}]}
        self.assertIn("ACTIVE_PLAN_STATUS_MISMATCH:EXEC-000047",validate_execution_closure(d))
        d["entries"][-1]["completion_plan"]["items"][0]["status"]="PLANEJADO"
        self.assertEqual(validate_execution_closure(d),[])

    def test_direct_subactivity_blocks_closure(self):
        d=fixture()
        row=d["entries"][0]
        row["formal_closure_check"]["status"]="CONCLUIDO"
        row["subactivities"]=[{"id":"EXEC-000001-A01","status":"PENDENTE"}]
        self.assertIn("OPEN_SUBACTIVITY:EXEC-000001-A01",validate_execution_closure(d))
    def test_duplicate_direct_and_planned_subactivity(self):
        d=fixture()
        row=d["entries"][0]
        row["subactivities"]=[{"id":"EXEC-000001-A01","status":"PENDENTE"}]
        d["entries"][-1]["completion_plan"]={"items":[{"id":row["id"],"status":row["status"],"subactivities":copy.deepcopy(row["subactivities"])}]}
        self.assertIn("DUPLICATE_SUBACTIVITY:EXEC-000001-A01",validate_execution_closure(d))

    def test_merger_reciprocal_link(self):
        d=fixture()
        original=d["entries"][-1]
        successor=copy.deepcopy(original)
        successor.update(id="EXEC-000063", merged_from=[original["id"]])
        original.update(status="MERGED", merger={"successor":successor["id"],"previous_status":"PLANEJADO","reason":"consolidation"})
        d["entries"].append(successor)
        self.assertEqual(validate_execution_closure(d), [])
        successor["merged_from"]=[]
        self.assertIn("INVALID_MERGER_LINK:EXEC-000062",validate_execution_closure(d))

    def test_merger_requires_documentation(self):
        d=fixture()
        d["entries"][-1]["status"]="MERGED"
        self.assertIn("MISSING_MERGER:EXEC-000062",validate_execution_closure(d))

    def test_merger_cannot_infer_closure(self):
        d=fixture()
        original=d["entries"][-1]
        successor=copy.deepcopy(original)
        successor.update(id="EXEC-000063", merged_from=[original["id"]])
        original.update(status="MERGED", merger={"successor":successor["id"],"previous_status":"PLANEJADO","reason":"consolidation"})
        d["entries"].append(successor)
        successor["formal_closure_check"]["status"]="CONCLUIDO"
        self.assertIn("MERGER_INHERITED_CLOSURE_GATE_PENDING:EXEC-000063",validate_execution_closure(d))

    def test_merger_reports_each_open_inherited_criterion(self):
        d=fixture()
        original=d["entries"][-1]
        successor=copy.deepcopy(original)
        successor.update(id="EXEC-000063", merged_from=[original["id"]])
        original.update(status="MERGED", merger={"successor":successor["id"],"previous_status":"PLANEJADO","reason":"consolidation"})
        d["entries"].append(successor)
        successor["formal_closure_check"]["status"]="CONCLUIDO"
        errors=validate_execution_closure(d)
        self.assertEqual(sum(e.startswith("OPEN_INHERITED_CRITERION:EXEC-000063:EXEC-000062:") for e in errors),13)

    def test_merger_reports_nested_inherited_subactivities(self):
        d=fixture()
        original=d["entries"][-1]
        successor=copy.deepcopy(original)
        successor.update(id="EXEC-000063", merged_from=[original["id"]])
        original.update(status="MERGED", merger={"successor":successor["id"],"previous_status":"PLANEJADO","reason":"consolidation"})
        original["completion_plan"]={"items":[{"id":original["id"],"status":"MERGED","subactivities":[{"id":"EXEC-000062-A01","status":"PARCIAL","remaining_activities":[{"id":"EXEC-000062-A01-T01","status":"PENDENTE"}]}]}]}
        d["entries"].append(successor)
        successor["formal_closure_check"]["status"]="CONCLUIDO"
        errors=validate_execution_closure(d)
        self.assertIn("OPEN_INHERITED_SUBACTIVITY:EXEC-000063:EXEC-000062-A01",errors)
        self.assertIn("OPEN_INHERITED_SUBACTIVITY:EXEC-000063:EXEC-000062-A01-T01",errors)

    def test_path_identity_collision(self):
        from validators.validate_registers import path_identity_collisions
        self.assertEqual(path_identity_collisions(["teste/index.html","teste/Index.html","other/index.html"]), [["teste/Index.html","teste/index.html"]])

    def test_path_identity_no_collision(self):
        from validators.validate_registers import path_identity_collisions
        self.assertEqual(path_identity_collisions(["a/index.html","b/index.html","a/index.html"]), [])

    def test_pilot_relationship_diagnostics(self):
        from validators.validate_registers import pilot_relationship_diagnostics
        result = pilot_relationship_diagnostics({"artifacts":[{"pilot_ref":"A"},{"pilot_ref":"C"}]}, {"pilots":[{"id":"A","contract_ref":"contract-a"},{"id":"B"}]})
        self.assertEqual(result["unlinked_pilots"], ["B"])
        self.assertEqual(result["without_explicit_contract_ref"], ["B"])
        self.assertEqual(result["unknown_pilot_refs"], ["C"])
