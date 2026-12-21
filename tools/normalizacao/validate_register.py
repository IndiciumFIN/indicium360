import json, re, sys
from pathlib import Path

def validate(data):
    errors = []
    rows = data["artifacts"]
    if len(rows) != data["inventory_count"]:
        errors.append("count mismatch")
    for field in ("artifact_id", "original_path"):
        values = [r.get(field) for r in rows]
        if any(not isinstance(v, str) or not v for v in values) or len(set(values)) != len(values):
            errors.append("invalid or duplicate " + field)
    for row in rows:
        if not re.fullmatch(r"[0-9a-f]{40}", str(row.get("git_blob_sha", ""))):
            errors.append("invalid blob SHA")
        if row.get("baseline_commit") != data.get("baseline_commit"):
            errors.append("baseline mismatch")
        if row.get("certification_status") == "CERTIFICADO" and (row.get("validation_status") != "VALIDADO" or not re.fullmatch(r"[0-9a-f]{64}", str(row.get("sha256", ""))) or not row.get("evidence_refs")):
            errors.append("unsupported certification")
    return errors

if __name__ == "__main__":
    errors = validate(json.loads(Path(sys.argv[1]).read_text(encoding="utf-8")))
    print("\n".join(errors) if errors else "PASS: structural checks")
    sys.exit(bool(errors))
