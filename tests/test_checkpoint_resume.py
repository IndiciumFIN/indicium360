import unittest
from copy import deepcopy
from validators.checkpoint_resume import resume, STAGES

class ResumeTests(unittest.TestCase):
    def setUp(self):
        self.fp = {s: "digest-"+s for s in STAGES}
        self.row = {"path":"a.py","blob_sha":"abc","stages":{s:"DONE" for s in STAGES},"stage_fingerprints":self.fp.copy(),"evidence":[{"stage":s,"ref":"evidence/"+s} for s in STAGES]}
    def run_resume(self, current=None, fp=None):
        return resume(self.row, deepcopy(self.row) if current is None else current, self.fp if fp is None else fp)
    def test_reuse(self):
        result=self.run_resume()
        self.assertTrue(all(result["stages"][s]=="DONE" for s in STAGES[:-1]))
        self.assertEqual(result["next_action"],"human_approval")
    def test_changed_blob(self):
        current=deepcopy(self.row)
        current["blob_sha"]="changed"
        self.assertTrue(all(s=="PENDING" for s in self.run_resume(current)["stages"].values()))
    def test_changed_dependency(self):
        fp=self.fp.copy()
        fp["pilot_mapping"]="changed"
        result=self.run_resume(fp=fp)
        self.assertEqual(result["next_action"],"pilot_mapping")
        self.assertTrue(all(result["stages"][s]=="PENDING" for s in STAGES[3:]))
    def test_missing_evidence(self):
        self.row["evidence"]=[]
        self.assertEqual(self.run_resume()["next_action"],"inventory")
    def test_missing_fingerprint(self):
        self.assertEqual(self.run_resume(fp={})["next_action"],"inventory")
    def test_candidate_not_reused(self):
        self.row["stages"]["classification"]="CANDIDATE"
        self.assertEqual(self.run_resume()["next_action"],"classification")
    def test_no_mutation(self):
        before=deepcopy(self.row)
        self.run_resume()
        self.assertEqual(self.row,before)

    def test_missing_identity(self):
        for key in ("path", "blob_sha"):
            with self.subTest(key=key):
                previous = deepcopy(self.row)
                previous.pop(key)
                self.assertEqual(resume(previous, deepcopy(previous), self.fp)["next_action"], "inventory")

    def test_malformed_evidence(self):
        for evidence in (None, {}, [None], [{"stage":"inventory","ref":[]}], [{"stage":"inventory","ref":" "}]):
            with self.subTest(evidence=evidence):
                previous = deepcopy(self.row)
                previous["evidence"] = evidence
                self.assertEqual(resume(previous, deepcopy(self.row), self.fp)["next_action"], "inventory")

    def test_malformed_history(self):
        for key in ("stages", "stage_fingerprints"):
            previous = deepcopy(self.row)
            previous[key] = None
            self.assertEqual(resume(previous, deepcopy(self.row), self.fp)["next_action"], "inventory")

    def test_invalid_current(self):
        with self.assertRaisesRegex(ValueError, "INVALID_CURRENT_CHECKPOINT"):
            resume(self.row, {}, self.fp)
        with self.assertRaisesRegex(ValueError, "INVALID_FINGERPRINTS"):
            resume(self.row, deepcopy(self.row), None)
