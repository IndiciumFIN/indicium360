"""Read-only execution batch; no formal closure or publication authority."""
import json
from collections import defaultdict
from validators.dependency_fingerprints import digest_bytes
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LEDGER = ROOT / "registers/execution/r.e.execution-ledger.register.json"
CHECKS = (
    ("EXEC-000063", ("validators.validate_registers",)),
    ("EXEC-000066", ("validators.inventory_checkpoints",)),
    ("EXEC-000065", ("validators.lab_activity_mapping",)),
)

def inventory_diagnostics():
    """Compare pinned source and candidate trees without mutating either."""
    source = json.loads((ROOT / "MAIN-INVENTORY.json").read_text(encoding="utf-8"))["commit"]
    def tree(ref):
        raw = subprocess.check_output(["git", "ls-tree", "-rz", ref], cwd=ROOT)
        rows = {}
        for item in raw.split(b"\x00"):
            if not item:
                continue
            meta, path = item.split(b"\t", 1)
            mode, kind, sha = meta.decode("ascii").split()
            if kind == "blob":
                rows[path.decode("utf-8", errors="surrogateescape")] = sha
        return rows
    left, right = tree(source), tree("HEAD")
    groups = defaultdict(list)
    for label, rows in (("source", left), ("candidate", right)):
        for path, sha in rows.items():
            groups[sha].append({"tree": label, "path": path})
    return {"source_commit": source, "source_count": len(left),
            "candidate_count": len(right), "overlap": sorted(left.keys() & right.keys()),
            "duplicate_groups": {k:v for k,v in groups.items() if len(v)>1},
            "candidate_inventory_digest": digest_bytes(json.dumps(right, sort_keys=True).encode()),
            "disposition": "DIAGNOSTIC_ONLY"}

def run_checks():
    ledger = json.loads(LEDGER.read_text(encoding="utf-8"))
    plan = [e["completion_plan"]["items"] for e in ledger["entries"] if "completion_plan" in e][-1]
    states = {e["id"]: e["status"] for e in plan}
    results = []
    for eid, modules in CHECKS:
        if states.get(eid) not in {"PARCIAL", "PLANEJADO", "PENDENTE", "EM_EXECUCAO"}:
            continue
        for module in modules:
            try:
                p = subprocess.run([sys.executable, "-m", module], cwd=ROOT,
                                   capture_output=True, text=True, timeout=300)
                results.append({"execution": eid, "module": module, "returncode": p.returncode,
                                "stdout": p.stdout, "stderr": p.stderr})
            except subprocess.TimeoutExpired:
                results.append({"execution": eid, "module": module, "returncode": 124,
                                "stderr": "TIMEOUT"})
    try:
        inventory = inventory_diagnostics()
        results.append({"execution":"EXEC-000069","returncode":0,"diagnostics":inventory})
        results.append({"execution":"EXEC-000070","returncode":0,"diagnostics_ref":"EXEC-000069"})
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        results.append({"execution":"EXEC-000069","returncode":1,"stderr":str(exc)})
    covered = {r["execution"] for r in results}
    return {"commit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
            "ledger_version": ledger["version"], "mode": "READ_ONLY_DIAGNOSTICS",
            "results": results, "open_without_diagnostic_handler": sorted(
                k for k,v in states.items() if v in {"PARCIAL","PLANEJADO","PENDENTE","EM_EXECUCAO"} and k not in covered),
            "formal_approval": "NOT_INFERRED", "publication": "DISABLED"}

def main():
    report = run_checks()
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return int(any(r["returncode"] != 0 for r in report["results"]))

if __name__ == "__main__":
    raise SystemExit(main())
