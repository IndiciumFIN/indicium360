import copy
import json
import unittest
from pathlib import Path
from validators.validate_registers import validate
from validators.register_versions import latest

ROOT = Path(__file__).resolve().parents[1]
def load(p):
    return json.loads((ROOT / p).read_text(encoding="utf-8"))

class RegisterTests(unittest.TestCase):
    def setUp(self):
        self.i = load("MAIN-INVENTORY.json")
        self.s = load(latest(ROOT, "artifact-work-status"))
        self.p = load(latest(ROOT, "pilot-registry"))
    def check(self, prefix):
        self.assertTrue(any(e.startswith(prefix) for e in validate(self.i,self.s,self.p)))
    def test_baseline(self):
        self.assertEqual(validate(self.i,self.s,self.p), [])
    def test_inventory_guard(self):
        for key, value, expected in (
            ("entries", [], "EMPTY_OR_INVALID_REGISTER"),
            ("truncated", True, "TRUNCATED_INVENTORY"),
            ("commit", "invalid", "INVALID_SOURCE_COMMIT"),
        ):
            with self.subTest(key=key):
                inventory = copy.deepcopy(self.i)
                inventory[key] = value
                self.assertIn(expected, validate(inventory, self.s, self.p))

    def test_duplicate_inventory_path(self):
        self.i["entries"].append(copy.deepcopy(self.i["entries"][0]))
        self.check("DUPLICATE_INVENTORY_PATH")

    def test_invalid_inventory_blob(self):
        row = next(x for x in self.i["entries"] if x["type"] == "blob")
        row["sha"] = "invalid"
        self.check("INVALID_BLOB_SHA")

    def test_invalid_inventory_path(self):
        row = next(x for x in self.i["entries"] if x["type"] == "blob")
        row["path"] = "../invalid"
        self.check("INVALID_INVENTORY_PATH")

    def test_inventory_without_blobs(self):
        self.i["entries"] = [{"type": "tree", "path": "directory"}]
        self.check("EMPTY_BLOB_INVENTORY")

    def test_malformed_inventory_row(self):
        self.i["entries"] = [{"path": "missing-type"}]
        self.check("INVALID_INVENTORY_ROW")

    def test_invalid_tree_path(self):
        self.i["entries"].append({"type": "tree", "path": "../invalid"})
        self.check("INVALID_INVENTORY_PATH")

    def test_duplicate_path(self):
        self.s["artifacts"].append(copy.deepcopy(self.s["artifacts"][0]))
        self.check("DUPLICATE_PATH")
    def test_duplicate_pilot(self):
        self.p["pilots"].append(copy.deepcopy(self.p["pilots"][0]))
        self.check("DUPLICATE_PILOT")
    def test_hash(self):
        self.s["artifacts"][0]["blob_sha"]="invalid"
        self.check("INVENTORY_MISMATCH")
    def test_missing_file(self):
        self.s["artifacts"].pop()
        self.check("INVENTORY_MISMATCH")
    def test_source(self):
        self.s["source_commit"]="invalid"
        self.check("SOURCE_COMMIT_MISMATCH")
    def test_pilot(self):
        self.s["artifacts"][0]["pilot_ref"]="unknown"
        self.check("PILOT_MISMATCH")
    def test_stage(self):
        self.s["artifacts"][0]["stages"].pop("inventory")
        self.check("STAGE_MISMATCH")
    def test_approval(self):
        self.s["artifacts"][0]["stages"]["human_approval"]="DONE"
        self.assertEqual(validate(self.i,self.s,self.p), [])
    def test_pilot_approval(self):
        self.p["pilots"][0]["approval"]="APPROVED"
        self.check("APPROVAL_NOT_SUPPORTED")
    def test_count(self):
        self.p["pilots"][0]["source_count"]+=1
        self.check("COUNT_MISMATCH")


class FunctionalCriterionTests(unittest.TestCase):
    def test_scoped_proposals(self):
        import tempfile
        import hashlib
        from tools.execution.orchestrator import propose_functional_criteria
        eid = "EXEC-000001"
        ledger = {"entries": [{"id": eid, "formal_closure_check": {
            "criteria": [{"id": "CHK-08", "status": "PENDENTE"}]}}]}
        plan = {"items": []}
        with tempfile.TemporaryDirectory() as folder:
            payload = b"functional fixture"
            (Path(folder) / "result.txt").write_bytes(payload)
            row = {"id": "case-1", "executor": "fixture", "build": "fixture",
                   "observed": "fixture", "file": "result.txt",
                   "sha256": hashlib.sha256(payload).hexdigest(), "status": "PASSOU"}
            scope = {"case-1": {"execution": eid, "criterion": "CHK-08"}}
            def propose(rows, bindings=scope):
                return propose_functional_criteria(ledger, plan, ["case-1"],
                                                   rows, folder, bindings)
            result = propose([row])
            self.assertEqual(result[0]["proposed_status"], "APROVADO")
            self.assertFalse(result[0]["formal_closure"])
            self.assertEqual(propose([{**row, "status": "FALHOU"}]), [])
            with self.assertRaisesRegex(ValueError, "UNKNOWN_FUNCTIONAL_SCOPE"):
                propose([row], {"case-1": {"execution": eid, "criterion": "CHK-99"}})
            with self.assertRaisesRegex(ValueError, "FUNCTIONAL_CASE_COVERAGE_MISMATCH"):
                propose([])
            with self.assertRaisesRegex(ValueError, "EVIDENCE_HASH_MISMATCH"):
                propose([{**row, "sha256": "0" * 64}])
            with self.assertRaisesRegex(ValueError, "FUNCTIONAL_SCOPE_COVERAGE_MISMATCH"):
                propose([row], {})
            ledger["entries"][0]["formal_closure_check"]["criteria"][0]["status"] = "APROVADO"
            self.assertEqual(propose([row]), [])

if __name__ == "__main__":
    unittest.main()
