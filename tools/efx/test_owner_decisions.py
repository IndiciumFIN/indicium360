"""Negative and positive tests for the owner-decision register (EXEC-000083, EXEC-000087).

Fail-closed contract: any invalid record rejects the whole register; nothing is
inferred, approved or bypassed without a complete decision record.
"""
import unittest

from tools.efx.executors import OWNER_DECISIONS, owner_decision

BASE = {
    "id": "DEC-TEST-001",
    "type": "HOMOLOGATION",
    "approved": True,
    "authorized_by": "Leivis (maintainer)",
    "authorization_source": "approval in conversation",
    "reason": "test decision",
    "evidence": {"commit": "a" * 40, "scope": "test scope"},
}


def register(*decisions):
    return {"version": "0.1.0", "decisions": list(decisions)}


class OwnerDecisionTests(unittest.TestCase):
    def test_valid_decision_is_returned(self):
        found = owner_decision(register(dict(BASE)), "HOMOLOGATION")
        self.assertEqual(found["id"], "DEC-TEST-001")

    def test_missing_register_returns_none(self):
        self.assertIsNone(owner_decision(None, "HOMOLOGATION"))
        self.assertIsNone(owner_decision({}, "HOMOLOGATION"))

    def test_tampered_decision_is_rejected(self):
        for mutation in (
            {"approved": False},
            {"authorization_source": "  "},
            {"authorized_by": ""},
            {"reason": None},
            {"evidence": {"commit": "short", "scope": "x"}},
            {"evidence": {"commit": "a" * 40}},
            {"id": ""},
            {"type": "OTHER"},
        ):
            row = dict(BASE)
            row.update({k: v for k, v in mutation.items() if k != "evidence"})
            if "evidence" in mutation:
                row["evidence"] = mutation["evidence"]
            self.assertIsNone(owner_decision(register(row), "HOMOLOGATION"), mutation)

    def test_tampered_registry_version_is_rejected(self):
        self.assertIsNone(owner_decision({"version": "9.9.9", "decisions": [dict(BASE)]}, "HOMOLOGATION"))

    def test_missing_decision_of_requested_type_returns_none(self):
        self.assertIsNone(owner_decision(register(dict(BASE)), "HISTORICAL_RECONCILIATION"))

    def test_target_matching_selects_only_the_requested_document(self):
        scoped = dict(BASE, id="DEC-TEST-002", evidence={"commit": "b" * 40, "scope": "s", "target": "doc.json"})
        data = register(dict(BASE), scoped)
        self.assertIsNone(owner_decision(data, "HOMOLOGATION", target="other.json"))
        self.assertEqual(owner_decision(data, "HOMOLOGATION", target="doc.json")["id"], "DEC-TEST-002")
        self.assertEqual(owner_decision(data, "HOMOLOGATION")["id"], "DEC-TEST-001")

    def test_duplicate_id_is_rejected(self):
        data = register(dict(BASE), dict(BASE, type="HISTORICAL_RECONCILIATION"))
        self.assertIsNone(owner_decision(data, "HOMOLOGATION"))
        self.assertIsNone(owner_decision(data, "HISTORICAL_RECONCILIATION"))

    def test_bypass_attempt_with_invalid_row_rejects_whole_register(self):
        data = register(dict(BASE), "not-a-dict")
        self.assertIsNone(owner_decision(data, "HOMOLOGATION"))

    def test_register_path_is_declared_once(self):
        self.assertEqual(OWNER_DECISIONS.count("owner-decisions"), 1)


if __name__ == "__main__":
    unittest.main()
