"""Create a new draft register with SHA256 values from immutable Git blobs."""
import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--previous-commit", required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[2]
    data = json.loads(args.source.read_text(encoding="utf-8"))
    match = re.fullmatch(r"0\.([0-9]+)\.0-draft", data["register_version"])
    if not match or not re.fullmatch(r"[0-9a-f]{40}", args.previous_commit):
        raise ValueError("invalid version or commit")
    source_path = args.source.resolve().relative_to(root).as_posix()
    committed = subprocess.check_output(["git", "-C", str(root), "show", args.previous_commit + ":" + source_path])
    if json.loads(committed) != data:
        raise ValueError("source differs from committed register")
    for row in data["artifacts"]:
        sha = row["git_blob_sha"]
        if not re.fullmatch(r"[0-9a-f]{40}", sha):
            raise ValueError("invalid blob SHA")
        blob = subprocess.check_output(["git", "-C", str(root), "cat-file", "blob", sha])
        digest = hashlib.sha256(blob).hexdigest()
        if row.get("sha256") and row["sha256"] != digest:
            raise ValueError("existing SHA256 mismatch")
        row["sha256"] = digest
    data["previous_register"] = {"path": source_path, "commit": args.previous_commit}
    data["register_version"] = f"0.{int(match.group(1))+1}.0-draft"
    with args.destination.open("x", encoding="utf-8") as out:
        json.dump(data, out, ensure_ascii=False, indent=2)
        out.write("\n")

if __name__ == "__main__":
    main()
