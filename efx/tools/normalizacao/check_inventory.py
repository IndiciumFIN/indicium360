"""Read-only reconciliation of a registered snapshot against an immutable Git tree."""
import argparse
import json
import subprocess
from pathlib import Path

def reconcile(snapshot, entries):
    expected = {}
    for row in snapshot["artifacts"]:
        path = row["path"]
        if path in expected:
            raise ValueError("duplicate registered path: " + path)
        expected[path] = (row["mode"], row["type"], row["blob_sha"])
    actual = {}
    for entry in entries:
        if not entry:
            continue
        metadata, raw_path = entry.split(b"\t", 1)
        mode, kind, sha = metadata.decode("ascii").split()
        path = raw_path.decode("utf-8", errors="surrogateescape")
        actual[path] = (mode, kind, sha)
    return {
        "registered": len(expected),
        "actual": len(actual),
        "missing": sorted(actual.keys() - expected.keys()),
        "extra": sorted(expected.keys() - actual.keys()),
        "changed": sorted(p for p in actual.keys() & expected.keys() if actual[p] != expected[p]),
        "count_mismatch": snapshot["count"] != len(expected),
    }

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("register", type=Path)
    parser.add_argument("--ref", required=True)
    parser.add_argument("--target", help="Optional newer commit to detect inventory drift")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[2]
    data = json.loads(args.register.read_text(encoding="utf-8"))
    matches = [s for s in data["snapshots"] if s["ref"] == args.ref]
    if len(matches) != 1:
        raise ValueError("expected exactly one matching snapshot")
    snapshot = matches[0]
    target = args.target or snapshot["commit"]
    sha = subprocess.check_output(["git", "-C", str(root), "rev-parse", "--verify", "--end-of-options", target + "^{commit}"], text=True).strip()
    entries = subprocess.check_output(["git", "-C", str(root), "ls-tree", "-r", "-z", sha]).split(b"\0")
    result = reconcile(snapshot, entries)
    print(json.dumps({"target": sha, **result}, indent=2))
    return int(any(result[k] for k in ("missing", "extra", "changed", "count_mismatch")))

if __name__ == "__main__":
    raise SystemExit(main())
