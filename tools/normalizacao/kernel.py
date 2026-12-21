"""EFX integrity kernel: read-only, fail closed, no self-referential hashes."""
import json
import subprocess
import sys
from pathlib import Path
from current_position import position

def verify(root):
    current = position(root, "HEAD")
    entries = {e["path"]: e for e in current["entries"] if e["type"] != "tree"}
    register = root / "gestao/normalizacao/register"
    files = sorted(register.glob("position.v*.json"), key=lambda p: tuple(map(int,p.name.split(".v")[1].removesuffix(".json").split("."))))
    if not files:
        raise ValueError("Missing position register")
    persisted = json.loads(files[-1].read_text(encoding="utf-8"))
    snapshots = persisted["snapshots"]
    known = {a["path"] for s in snapshots for a in s["artifacts"]}
    # Register documents are dynamically inventoried, not required to contain their own hash.
    derived = {p for p in entries if p.startswith("gestao/normalizacao/register/") and p.endswith(".json")}
    invalid = []
    for p in sorted(derived):
        try:
            json.loads(subprocess.check_output(["git","-C",str(root),"show","HEAD:"+p]))
        except (ValueError, subprocess.CalledProcessError):
            invalid.append(p)
    missing = sorted(set(entries)-known-derived)
    return {"commit":current["commit"],"inventory":current,"unregistered":missing,"invalid_register_json":invalid,"derived_registers":sorted(derived),"status":"HOLD" if missing or invalid else "PASS_INVENTORY_ONLY","certification":"NOT_INFERRED"}

if __name__ == "__main__":
    report = verify(Path(__file__).resolve().parents[2])
    print(json.dumps(report,indent=2))
    sys.exit(report["status"] != "PASS_INVENTORY_ONLY")
