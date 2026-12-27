import unittest
from validators.lab_activity_mapping import validate

class LabMappingTests(unittest.TestCase):
    def setUp(self):
        self.lab={"source_commit":"c","entries":[{"path":"a","sha":"b","type":"blob"}]}
        self.reg={"mapping":{"source_commit":"c","entries":[{"path":"a","blob_sha":"b","activity_ref":"A","status":"CANDIDATE"}]},"activities":[{"id":"A","artifact_refs":["a"],"approval":"PENDING"}]}
    def test_valid(self):
        self.assertEqual(validate(self.lab,self.reg),[])
    def test_duplicate(self):
        self.reg["mapping"]["entries"]*=2
        self.assertIn("ARTIFACT_IDENTITY_MISMATCH",validate(self.lab,self.reg))
    def test_reverse(self):
        self.reg["activities"][0]["artifact_refs"]=[]
        self.assertIn("REVERSE_MAPPING_MISMATCH:A",validate(self.lab,self.reg))
    def test_approval(self):
        self.reg["activities"][0]["approval"]="APPROVED"
        self.assertIn("UNAUTHORIZED_APPROVAL:A",validate(self.lab,self.reg))
    def test_source(self):
        self.reg["mapping"]["source_commit"]="other"
        self.assertIn("SOURCE_COMMIT_MISMATCH",validate(self.lab,self.reg))

    def test_empty_scope_rejected(self):
        self.lab["entries"]=[]
        self.reg["mapping"]["entries"]=[]
        self.reg["activities"]=[]
        self.assertIn("EMPTY_OR_INVALID_SCOPE",validate(self.lab,self.reg))
    def test_truncated_scope_rejected(self):
        self.lab["truncated"]=True
        self.assertIn("EMPTY_OR_TRUNCATED_INVENTORY",validate(self.lab,self.reg))
    def test_duplicate_inventory_path_rejected(self):
        self.lab["entries"].append(dict(path="a",sha="c",type="tree"))
        self.assertIn("ARTIFACT_IDENTITY_MISMATCH",validate(self.lab,self.reg))
    def test_duplicate_reverse_reference_rejected(self):
        self.reg["activities"][0]["artifact_refs"]=["a","a"]
        self.assertIn("DUPLICATE_ARTIFACT_REFS:A",validate(self.lab,self.reg))
