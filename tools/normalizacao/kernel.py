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
    # Select a single baseline; never union unrelated branch versions.
    candidates = [s for s in snapshots if s["ref"] == "auto/efx/governanca-register"]
    if len(candidates) != 1:
        raise ValueError("Missing or ambiguous candidate baseline")
    known = {a["path"]: a for a in candidates[0]["artifacts"]}
    # Register documents are dynamically inventoried, not required to contain their own hash.
    derived = {p for p in entries if p.startswith("gestao/normalizacao/register/") and p.endswith(".json")}
    invalid = []
    for p in sorted(derived):
        try:
            json.loads(subprocess.check_output(["git","-C",str(root),"show","HEAD:"+p]))
        except (ValueError, subprocess.CalledProcessError):
            invalid.append(p)
    missing = sorted(set(entries)-set(known)-derived)
    removed = sorted(set(known)-set(entries))
    changed = sorted(p for p in set(known) & set(entries) - derived if any(known[p].get(k) != entries[p].get(k) for k in ("sha","mode","type")))
    return {"commit":current["commit"],"inventory":current,"unregistered":missing,"removed":removed,"changed":changed,"invalid_register_json":invalid,"derived_registers":sorted(derived),"status":"HOLD" if missing or invalid or removed or changed else "PASS_INVENTORY_ONLY","certification":"NOT_INFERRED"}

if __name__ == "__main__":
    report = verify(Path(__file__).resolve().parents[2])
    print(json.dumps(report,indent=2))
    sys.exit(report["status"] != "PASS_INVENTORY_ONLY")
