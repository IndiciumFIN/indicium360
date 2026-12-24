"""Regression tests for candidate projections."""
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "products/python"))
from projections import load_catalog, project, MODES

class ProjectionTests(unittest.TestCase):
    def test_identity_and_coverage(self):
        catalog = load_catalog()
        expected = [x["canonical_id"] for x in catalog["items"]]
        self.assertEqual(len(expected), 38)
        for mode in MODES:
            result = project(mode, catalog)
            self.assertEqual([x["canonical_id"] for x in result["items"]], expected)
            self.assertEqual(result["status"], "CANDIDATE")
            self.assertTrue(all(x["source_layer"] == "CORE_EXTRACTED" for x in result["items"]))

    def test_extensions(self):
        for mode in MODES:
            rows = project(mode)["extensions"]
            self.assertEqual(len(rows), 8)
            self.assertTrue(all(x["source_layer"] == "FINANCE_EXTENSION" and x["status"] == "BACKLOG" for x in rows))

    def test_fields(self):
        catalog = load_catalog()
        for mode, fields in (("SMART", ("search_intent", "python")), ("EFX", ("finance", "assurance", "execution")), ("FAMILIAR", ("education", "summary"))):
            for original, projected in zip(catalog["items"], project(mode, catalog)["items"]):
                for field in fields:
                    self.assertEqual(original[field], projected[field])

    def test_invalid_mode(self):
        with self.assertRaises(ValueError):
            project("INVALID")

if __name__ == "__main__":
    unittest.main()
