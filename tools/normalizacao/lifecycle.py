"""Fail-closed candidate lifecycle. No Git writes or inferred approvals."""
import re

TRANSITIONS = {
    "CANDIDATE_ONLY": {"IN_VALIDATION"},
    "IN_VALIDATION": {"VALIDATED", "HOLD", "FAILED"},
    "VALIDATED": {"APPROVED", "HOLD"},
    "APPROVED": {"INTEGRATED", "HOLD"},
    "INTEGRATED": {"CERTIFIED", "HOLD"},
    "CERTIFIED": {"CLOSED", "HOLD"},
    "HOLD": {"IN_VALIDATION"},
    "FAILED": {"IN_VALIDATION"},
    "CLOSED": set(),
}
REQUIRED = {
    "IN_VALIDATION": ("activity_id", "issue", "pr"),
    "VALIDATED": ("integrity_run", "regression_run"),
    "APPROVED": ("owner_acceptance",),
    "INTEGRATED": ("merge_commit",),
    "CERTIFIED": ("post_merge_run",),
    "CLOSED": ("register_evidence",),
}

def transition(record, target, evidence):
    current = record["state"]
    if target not in TRANSITIONS.get(current, set()):
        raise ValueError("forbidden transition")
    if not re.fullmatch(r"[0-9a-f]{40}", record.get("head_sha", "")):
        raise ValueError("invalid candidate SHA")
    if evidence.get("head_sha") != record["head_sha"]:
        raise ValueError("stale evidence")
    for field in REQUIRED.get(target, ()):
        if not evidence.get(field):
            raise ValueError("missing evidence: " + field)
    if target in {"VALIDATED","CERTIFIED"} and evidence.get("result") != "PASS":
        raise ValueError("validation not passed")
    if target in {"HOLD","FAILED"} and not evidence.get("reason"):
        raise ValueError("missing failure reason")
    return {**record,"state":target,"history":[*record.get("history",[]),{"from":current,"to":target,"evidence":dict(evidence)}]}
