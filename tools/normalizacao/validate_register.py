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


def verify_git_baseline(data, root):
    """Compare register against immutable Git tree, not working-tree bytes."""
    import subprocess
    raw = subprocess.check_output(["git", "-C", str(root), "ls-tree", "-r", "-z", data["baseline_commit"]])
    actual = {}
    for entry in raw.split(b"\0"):
        if not entry:
            continue
        header, name = entry.split(b"\t", 1)
        mode, kind, sha = header.decode("ascii").split()
        if kind == "blob":
            actual[name.decode("utf-8")] = (mode, sha)
    expected = {r["original_path"]: (r["git_mode"], r["git_blob_sha"]) for r in data["artifacts"]}
    return [] if actual == expected else ["Git baseline tree mismatch"]


def verify_content(data, root):
    import hashlib
    import subprocess
    errors = []
    for row in data["artifacts"]:
        blob = subprocess.check_output(["git", "-C", str(root), "cat-file", "blob", row["git_blob_sha"]])
        digest = hashlib.sha256(blob).hexdigest()
        if row.get("sha256") and row["sha256"] != digest:
            errors.append("SHA256 mismatch: " + row["original_path"])
        if row.get("certification_status") == "CERTIFICADO":
            current = subprocess.run(["git", "-C", str(root), "rev-parse", "HEAD:" + row["original_path"]], capture_output=True, text=True)
            if current.returncode or current.stdout.strip() != row["git_blob_sha"]:
                errors.append("stale certification: " + row["original_path"])
    return errors

if __name__ == "__main__":
    data = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    errors = validate(data)
    if not errors and "--git" in sys.argv[2:]:
        errors += verify_git_baseline(data, Path(__file__).resolve().parents[2])
        if not errors:
            errors += verify_content(data, Path(__file__).resolve().parents[2])
    print("\n".join(errors) if errors else "PASS: structural checks")
    sys.exit(bool(errors))
