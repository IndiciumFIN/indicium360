"""Candidate inventory-stage fingerprints; no inferred completion."""
import json
from pathlib import Path
from validators.dependency_fingerprints import fingerprint, digest_bytes

def inventory_fingerprints(inventory, status, inventory_bytes):
    expected = {x["path"]: x["sha"] for x in inventory["entries"] if x["type"] == "blob"}
    rows = status["artifacts"]
    actual = {x["path"]: x["blob_sha"] for x in rows}
    if len(actual) != len(rows) or actual != expected:
        raise ValueError("INVENTORY_MISMATCH")
    source = digest_bytes(inventory_bytes)
    return {x["path"]: fingerprint("inventory", {
        "inventory_document": source,
        "git_blob_identity": digest_bytes(x["blob_sha"].encode("ascii")),
        "path": digest_bytes(x["path"].encode("utf-8"))
    }) for x in rows}

def main():
    from validators.register_versions import latest
    root = Path(__file__).resolve().parents[1]
    raw = (root / "MAIN-INVENTORY.json").read_bytes()
    status = json.loads(latest(root, "artifact-work-status").read_text(encoding="utf-8"))
    expected = inventory_fingerprints(json.loads(raw), status, raw)
    mismatches = [x["path"] for x in status["artifacts"] if x.get("stage_fingerprints", {}).get("inventory") != expected[x["path"]]]
    print(json.dumps({"status":"FAIL" if mismatches else "PASS_CANDIDATE_INVENTORY_FINGERPRINTS","count":len(expected),"mismatches":mismatches}))
    return int(bool(mismatches))

if __name__ == "__main__":
    raise SystemExit(main())
