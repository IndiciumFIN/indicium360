"""EFX integrity kernel: read-only, fail closed, no self-referential hashes."""
import json
import os
import subprocess
import sys
from pathlib import Path
from current_position import position
from validate_git_policy import validate as validate_policy
from validate_metamodel import validate as validate_model
from git_state import collect, reconcile
from authorization import validate_remediation
import re

def re_has_trailer(message):
    return bool(re.search(r'^Activities:', message, re.M))

def latest(register, family):
    files = sorted(register.glob(family+".v*.json"), key=lambda p: tuple(map(int,p.name.split(".v")[1].removesuffix(".json").split("."))))
    if not files:
        raise ValueError("Missing register: "+family)
    return files[-1]

def verify(root):
    root = Path(root).resolve()
    git_root = Path(subprocess.check_output(["git","-C",str(root),"rev-parse","--show-toplevel"],text=True).strip()).resolve()
    namespace = root.relative_to(git_root).as_posix()
    prefix = "" if namespace == "." else namespace + "/"
    current = position(root, "HEAD")
    entries = {e["path"]: e for e in current["entries"] if e["type"] != "tree"}
    register = root / "gestao/normalizacao/register"
    persisted = json.loads(latest(register, "position").read_text(encoding="utf-8"))
    snapshots = persisted["snapshots"]
    # Select a single baseline; never union unrelated branch versions.
    ref = os.environ.get("GITHUB_HEAD_REF") or os.environ.get("GITHUB_REF_NAME")
    if not ref:
        ref = subprocess.check_output(["git","-C",str(root),"branch","--show-current"],text=True).strip()
    if prefix:
        audit = json.loads((register / "audit-remediation.v0.1.0.json").read_text(encoding="utf-8"))
        candidates = [{"commit":audit["baseline"]["commit"],"artifacts":[dict(e,path=e["path"][len(prefix):]) for e in audit["baseline"]["entries"] if e["path"].startswith(prefix)]}]
    else:
        candidates = [s for s in snapshots if s["ref"] == ref]
    if len(candidates) != 1:
        raise ValueError("Missing or ambiguous candidate baseline")
    known = {a["path"]: a for a in candidates[0]["artifacts"]}
    # Register documents are dynamically inventoried, not required to contain their own hash.
    derived = {p for p in entries if p.startswith("gestao/normalizacao/register/") and p.endswith(".json")}
    invalid = []
    for p in sorted(derived):
        try:
            json.loads(subprocess.check_output(["git","-C",str(root),"show","HEAD:"+prefix+p]))
        except (ValueError, subprocess.CalledProcessError):
            invalid.append(p)
    # Only explicitly registered additions may extend the immutable snapshot.
    ledger = json.loads(latest(register, "commits").read_text(encoding="utf-8"))
    if prefix:
        ledger = {"records": []}  # historical branch ledger is evidence, not main authorization
    baseline = candidates[0]["commit"]
    actual_baseline = {e["path"]: e for e in position(root, baseline)["entries"] if e["type"] != "tree"}
    identity = lambda e: tuple(e.get(k) for k in ("sha","mode","type"))
    baseline_errors = [] if {p:identity(e) for p,e in known.items()} == {p:identity(e) for p,e in actual_baseline.items()} else ["snapshot differs from Git baseline"]
    def git(*args):
        return subprocess.check_output(["git","-C",str(root),*args])
    if subprocess.call(["git","-C",str(root),"merge-base","--is-ancestor",baseline,"HEAD"]) != 0:
        baseline_errors.append("baseline not ancestor of HEAD")
    declared = set()
    ledger_errors = []
    for row in ledger["records"]:
        sha = row.get("sha","")
        try:
            full = git("rev-parse","--verify",sha+"^{commit}").decode().strip()
            if subprocess.call(["git","-C",str(root),"merge-base","--is-ancestor",full,"HEAD"]) != 0:
                continue
            if subprocess.call(["git","-C",str(root),"merge-base","--is-ancestor",full,baseline]) == 0:
                continue
            paths = set(git("diff-tree","--root","--no-commit-id","--name-only","-r","-z",full).decode().split("\0"))
            for p in row.get("artifacts",[]):
                if prefix+p not in paths:
                    ledger_errors.append("path not changed by declared commit: "+p)
                    continue
                if p in entries:
                    historical = {e["path"]:e for e in position(root,full)["entries"]}
                    if p not in historical or identity(historical[p]) != identity(entries[p]):
                        continue
                    declared.add(p)
        except (ValueError, subprocess.CalledProcessError):
            ledger_errors.append("unresolved commit: "+sha)
    # Main changes are derived from actual commits, with explicit activity trailers.
    # No self-referential ledger write is required.
    if prefix:
        allowed = (prefix, ".github/workflows/efx-integrity.yml")
        auth = json.loads(git("show","HEAD:"+prefix+"gestao/normalizacao/register/authorization.v0.1.0.json"))
        checkpoint = auth["checkpoint"]
        if subprocess.call(["git","-C",str(root),"merge-base","--is-ancestor",checkpoint,"HEAD"]) != 0:
            ledger_errors.append("authorization checkpoint not ancestor")
        governed = set(git("rev-list",checkpoint+"..HEAD").decode().splitlines())
        for sha in git("rev-list","--reverse",baseline+"..HEAD").decode().splitlines():
            message = git("show","-s","--format=%B",sha).decode()
            paths = set(git("diff-tree","--root","-m","--no-commit-id","--name-only","-r","-z",sha).decode().split("\0")) - {""}
            scoped = {p for p in paths if p.startswith(prefix) or p == allowed[1]}
            if not scoped:
                continue
            if paths - scoped:
                ledger_errors.append("mixed project commit: "+sha)
            errors = validate_remediation(message, paths, auth, sha in governed)
            # Historical omissions remain recorded; only exact SHA/path matches
            # may reconcile a missing trailer, never other policy violations.
            if errors == ["missing or ambiguous Activities trailer"] and sha in governed and not re_has_trailer(message):
                records = auth.get("reconciliacao_historica_proposta", {}).get("registros", [])
                matches = [row for row in records if row.get("sha") == sha]
                if len(matches) == 1:
                    row = matches[0]
                    activity = row.get("activity")
                    if (paths == set(row.get("paths", [])) and activity in auth["activities"]
                            and not validate_remediation(message.rstrip() + "\n\nActivities: " + activity, paths, auth, True)):
                        errors = []
            if errors:
                ledger_errors.extend(sha + ": " + error for error in errors)
                continue
            historical = {e["path"]:e for e in position(root,sha)["entries"]}
            for path in scoped:
                if not path.startswith(prefix):
                    continue
                p = path[len(prefix):]
                if p in entries and p in historical and identity(entries[p]) == identity(historical[p]):
                    declared.add(p)
    # The current ledger cannot contain its own commit SHA.
    self_path = latest(register, "commits").relative_to(root).as_posix()
    missing = sorted(set(entries)-set(known)-declared-({self_path} if not prefix else set()))
    removed = sorted(set(known)-set(entries))
    changed = sorted(p for p in set(known) & set(entries) if identity(known[p]) != identity(entries[p]) and p not in declared)
    checks = {"baseline":baseline_errors,"ledger":ledger_errors}
    for name, filename, validator in (
        ("governance", latest(register, "git-governance").name, lambda data: validate_policy(data)),
        ("metamodel", latest(register, "metamodel").name, lambda data: validate_model(root, data)),
    ):
        try:
            data = json.loads(subprocess.check_output(["git","-C",str(root),"show","HEAD:"+prefix+"gestao/normalizacao/register/"+filename]))
            if name == "governance" and os.environ.get("GITHUB_ACTIONS") == "true":
                data = reconcile(data, collect(os.environ["GITHUB_REPOSITORY"], os.environ["GITHUB_TOKEN"]))
            checks[name] = validator(data)
        except Exception as exc:
            checks[name] = [type(exc).__name__ + ": " + str(exc)]
    return {"checks":checks,"commit":current["commit"],"inventory":current,"unregistered":missing,"removed":removed,"changed":changed,"invalid_register_json":invalid,"parsed_registers":sorted(derived),"status":"HOLD" if missing or invalid or removed or changed or any(checks.values()) else "PASS_IMPLEMENTED_CHECKS","certification":"NOT_INFERRED"}

if __name__ == "__main__":
    report = verify(Path(__file__).resolve().parents[2])
    print(json.dumps(report,indent=2))
    sys.exit(report["status"] != "PASS_IMPLEMENTED_CHECKS")
