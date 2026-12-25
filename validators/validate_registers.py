"""Candidate register reconciliation; no approval inferred."""
import json
from collections import Counter
from pathlib import Path
from validators.register_versions import latest

# Candidate stage vocabulary; legacy aliases retained.
STAGE_STATES = {"DONE", "CONCLUIDO", "CANDIDATE", "CANDIDATO", "PENDING", "PENDENTE", "PARTIAL", "PARCIAL"}

# Provisional contextual constraints; no transition authorization inferred.
STAGE_ALLOWED = {
    "inventory": {"DONE", "CONCLUIDO"},
    "classification": {"PENDING", "PENDENTE", "CANDIDATE", "CANDIDATO", "DONE", "CONCLUIDO"},
    "content_review": {"PENDING", "PENDENTE", "PARTIAL", "PARCIAL", "DONE", "CONCLUIDO"},
    "pilot_mapping": {"PENDING", "PENDENTE", "CANDIDATE", "CANDIDATO", "DONE", "CONCLUIDO"},
    "normative_mapping": {"PENDING", "PENDENTE", "PARTIAL", "PARCIAL", "CANDIDATE", "CANDIDATO", "DONE", "CONCLUIDO"},
    "contract_validation": {"PENDING", "PENDENTE", "PARTIAL", "PARCIAL", "DONE", "CONCLUIDO"},
    "technical_completion": {"PENDING", "PENDENTE", "PARTIAL", "PARCIAL", "DONE", "CONCLUIDO"},
    "human_approval": {"PENDING", "PENDENTE"},
}

# Provisional transition check for unchanged artifact identities.
STATE_ALIASES = {"DONE":"CONCLUIDO", "CANDIDATE":"CANDIDATO", "PENDING":"PENDENTE", "PARTIAL":"PARCIAL"}

def validate_transitions(previous, current):
    errors = []
    old = {(x["path"], x["blob_sha"]): x for x in previous["artifacts"]}
    for row in current["artifacts"]:
        prior = old.get((row["path"], row["blob_sha"]))
        if prior is None:
            continue
        for stage, value in row["stages"].items():
            before = prior["stages"].get(stage)
            if not isinstance(before, str) or not isinstance(value, str):
                errors.append("INVALID_TRANSITION_STATE:"+row["path"]+":"+stage)
                continue
            before = STATE_ALIASES.get(before, before)
            after = STATE_ALIASES.get(value, value)
            if before not in STATE_ALIASES.values() or after not in STATE_ALIASES.values():
                errors.append("INVALID_TRANSITION_STATE:"+row["path"]+":"+stage)
                continue
            if before == "CONCLUIDO" and after != before:
                errors.append("COMPLETION_REGRESSION:"+row["path"]+":"+stage)
    return sorted(errors)

def validate(inventory, status, pilots):
    errors = []
    expected = {x["path"]: x["sha"] for x in inventory["entries"] if x["type"] == "blob"}
    rows = status["artifacts"]
    actual = {x["path"]: x["blob_sha"] for x in rows}
    registry = {x["id"]: x for x in pilots["pilots"]}
    if len(actual) != len(rows): errors.append("DUPLICATE_PATH")
    if len(registry) != len(pilots["pilots"]): errors.append("DUPLICATE_PILOT")
    if actual != expected: errors.append("INVENTORY_MISMATCH")
    if status["source_commit"] != inventory["commit"] or pilots["source_commit"] != inventory["commit"]: errors.append("SOURCE_COMMIT_MISMATCH")
    counts = Counter(x["pilot_ref"] for x in rows)
    for x in rows:
        p = registry.get(x["pilot_ref"])
        if not p or p["type"] != x["semantic_candidate"]: errors.append("PILOT_MISMATCH:"+x["path"])
        if set(x["stages"]) != set(status["stages"]): errors.append("STAGE_MISMATCH:"+x["path"])
        for stage, value in x["stages"].items():
            if not isinstance(value, str) or value not in STAGE_STATES:
                errors.append("INVALID_STAGE_STATE:"+x["path"]+":"+stage)
            elif stage not in STAGE_ALLOWED or value not in STAGE_ALLOWED[stage]:
                errors.append("STAGE_STATE_NOT_ALLOWED:"+x["path"]+":"+stage)
        if x["stages"].get("human_approval") not in {"PENDING", "PENDENTE"}: errors.append("APPROVAL_NOT_SUPPORTED:"+x["path"])
    for key, p in registry.items():
        if counts[key] != p["source_count"]: errors.append("COUNT_MISMATCH:"+key)
        if p["approval"] not in {"PENDING", "PENDENTE"}: errors.append("APPROVAL_NOT_SUPPORTED:"+key)
    return sorted(errors)

def main():
    root = Path(__file__).resolve().parents[1]
    def load(path): return json.loads((root / path).read_text(encoding="utf-8"))
    try:
        errors = validate(load("MAIN-INVENTORY.json"), load(latest(root, "artifact-work-status")), load(latest(root, "pilot-registry")))
    except (KeyError, TypeError, ValueError, OSError, AttributeError) as exc:
        errors = ["INVALID_REGISTER:"+str(exc)]
    print(json.dumps({"status":"FAIL" if errors else "PASS_CANDIDATE_RECONCILIATION","errors":errors,"approval":"NOT_INFERRED"}))
    return int(bool(errors))

if __name__ == "__main__":
    raise SystemExit(main())
