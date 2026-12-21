"""Validate candidate governance records; no network or write privileges."""
import json
import sys
from pathlib import Path

def validate(data):
    errors = []
    if data.get("project") != "EFX" or data.get("authority") != "main":
        errors.append("GIT-001: invalid project or authority")
    excluded = {"indicium360", "plano/indicium360-recuperacao"}
    prs = {p["number"]: p for p in data["prs"]}
    issues = {i["number"] for i in data["issues"]}
    for p in prs.values():
        if p["head"] in excluded or p["base"] in excluded:
            errors.append("GIT-002: cross-project PR")
    for b in data["branches"]:
        name = b["name"]
        if name in excluded:
            errors.append("GIT-002: cross-project branch")
        if name.startswith("auto/efx/"):
            linked = [prs[n] for n in b["prs"] if n in prs and prs[n]["head"] == name and prs[n]["state"] == "open"]
            if not linked:
                errors.append("GIT-004: missing open PR: " + name)
            if not b.get("activity_id") or b.get("issue") not in issues:
                errors.append("GIT-004: missing activity or issue: " + name)
    for c in data.get("candidate_assessments", []):
        if c.get("ahead", 0) and c.get("status") in {"APPROVED", "INTEGRATED", "CERTIFIED"}:
            if c.get("regression") != "PASS" or not c.get("evidence"):
                errors.append("GIT-006: missing regression evidence: " + c["branch"])
    return errors

if __name__ == "__main__":
    errors = validate(json.loads(Path(sys.argv[1]).read_text(encoding="utf-8")))
    print(json.dumps({"errors": errors}, indent=2))
    sys.exit(bool(errors))
