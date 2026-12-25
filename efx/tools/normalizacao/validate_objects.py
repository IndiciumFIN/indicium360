"""Read-only candidate contract validator; not a certification engine."""
import json
import re
import sys
from datetime import datetime
from pathlib import Path

def validate_catalog(catalog):
    errors = []
    groups = catalog["groups"]
    seen = set()
    for row in catalog["objects"]:
        kind = row["type"]
        if kind in seen:
            errors.append(("R00-DUP", kind, "duplicate type"))
        seen.add(kind)
        if set(row["template"]) != set(groups):
            errors.append(("R00-GROUP", kind, "envelope groups differ"))
        if set(row["template"]["payload"]) != set(row["required_payload"]):
            errors.append(("R00-PAYLOAD", kind, "payload fields differ"))
        if row["template"]["identity"]["object_type"] != kind:
            errors.append(("R00-TYPE", kind, "identity type differs"))
        try:
            re.compile(row["id_pattern"])
        except re.error:
            errors.append(("R00-PATTERN", kind, "invalid identifier pattern"))
    return errors

def validate_instance(obj, catalog):
    errors = []
    kind = obj.get("identity", {}).get("object_type")
    rows = [r for r in catalog["objects"] if r["type"] == kind]
    if len(rows) != 1:
        return [("R00-TYPE", kind, "unknown or ambiguous object type")]
    row = rows[0]
    if set(obj) != set(catalog["groups"]):
        errors.append(("R00-GROUP", kind, "envelope groups differ"))
    ident = obj["identity"].get("id")
    if not isinstance(ident, str) or not re.fullmatch(row["id_pattern"], ident):
        errors.append(("R00-ID", kind, "identifier format invalid"))
    for field in row["required_payload"]:
        if obj.get("payload", {}).get(field) is None:
            errors.append(("R00-REQUIRED", field, "required value missing"))
    dates = {}
    for field, value in obj.get("temporality", {}).items():
        if value is not None:
            try:
                dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
                if dt.tzinfo is None:
                    raise ValueError("timezone required")
                dates[field] = dt
            except (ValueError, AttributeError, TypeError):
                errors.append(("R00-TIME", field, "invalid offset-aware timestamp"))
    for start, end in (("valid_from","valid_until"), ("recorded_from","recorded_until")):
        if start in dates and end in dates and dates[start] >= dates[end]:
            errors.append(("R00-INTERVAL", start, "start must precede end"))
    if obj.get("lifecycle", {}).get("status") == "ACTIVE":
        errors.append(("R00-DRAFT", kind, "candidate contract cannot authorize active objects"))
    return errors

if __name__ == "__main__":
    root = Path(__file__).resolve().parents[2]
    catalog = json.loads((root / "gestao/normalizacao/register/object-contracts.v0.1.0.json").read_text(encoding="utf-8"))
    errors = validate_catalog(catalog)
    if len(sys.argv) > 1:
        errors += validate_instance(json.loads(Path(sys.argv[1]).read_text(encoding="utf-8")), catalog)
    print(json.dumps({"errors": errors, "status": "FAIL" if errors else "PASS_CANDIDATE_CHECKS", "normative_conformity": "NOT_ASSESSED"}, indent=2))
    sys.exit(bool(errors))
