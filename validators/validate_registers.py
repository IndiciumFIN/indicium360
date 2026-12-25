"""Candidate register reconciliation; no approval inferred."""
import json
from collections import Counter
from pathlib import Path
from validators.register_versions import latest

# Candidate stage vocabulary; legacy aliases retained.
STAGE_STATES = {"DONE", "CONCLUIDO", "CANDIDATE", "CANDIDATO", "PENDING", "PENDENTE", "PARTIAL", "PARCIAL"}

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
