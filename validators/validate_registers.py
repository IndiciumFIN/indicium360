"""Candidate register reconciliation; no approval inferred."""
import json
from collections import Counter
from pathlib import Path
from validators.register_versions import latest

# Candidate stage vocabulary; legacy aliases retained.
STAGE_STATES = {"DONE", "CONCLUIDO", "CANDIDATE", "CANDIDATO", "PENDING", "PENDENTE", "PARTIAL", "PARCIAL"}

# Provisional contextual constraints; no transition authorization inferred.
STAGE_ALLOWED = {
    "inventory": {"DONE", "CONCLUIDO"},
    "classification": {"PENDING", "PENDENTE", "CANDIDATE", "CANDIDATO", "DONE", "CONCLUIDO"},
    "content_review": {"PENDING", "PENDENTE", "PARTIAL", "PARCIAL", "DONE", "CONCLUIDO"},
    "pilot_mapping": {"PENDING", "PENDENTE", "CANDIDATE", "CANDIDATO", "DONE", "CONCLUIDO"},
    "normative_mapping": {"PENDING", "PENDENTE", "PARTIAL", "PARCIAL", "CANDIDATE", "CANDIDATO", "DONE", "CONCLUIDO"},
    "contract_validation": {"PENDING", "PENDENTE", "PARTIAL", "PARCIAL", "DONE", "CONCLUIDO"},
    "technical_completion": {"PENDING", "PENDENTE", "PARTIAL", "PARCIAL", "DONE", "CONCLUIDO"},
    "human_approval": {"PENDING", "PENDENTE"},
}

# Provisional transition check for unchanged artifact identities.
STATE_ALIASES = {"DONE":"CONCLUIDO", "CANDIDATE":"CANDIDATO", "PENDING":"PENDENTE", "PARTIAL":"PARCIAL"}


def validate_preliminary_manifest(manifest, raw, commit, run_id, attempt):
    """Validate transport integrity, not independent auditor provenance."""
    import hashlib
    expected = {"commit": commit, "run_id": run_id, "run_attempt": attempt,
                "kind": "PRELIMINARY_NOT_INDEPENDENT",
                "sha256": hashlib.sha256(raw).hexdigest()}
    if manifest != expected:
        return False
    try:
        result = json.loads(raw)
        return isinstance(result, dict) and result.get("status") == "PASS_CANDIDATE_RECONCILIATION" and result.get("errors") == [] and result.get("approval") == "NOT_INFERRED"
    except (ValueError, TypeError):
        return False

def validate_transitions(previous, current):
    errors = []
    for label, register in (("PREVIOUS", previous), ("CURRENT", current)):
        if not isinstance(register, dict) or not isinstance(register.get("artifacts"), list):
            return ["INVALID_TRANSITION_REGISTER:" + label]
        identities = set()
        for row in register["artifacts"]:
            if not isinstance(row, dict) or not all(isinstance(row.get(k), str) for k in ("path", "blob_sha")) or not isinstance(row.get("stages"), dict) or not all(isinstance(k, str) for k in row["stages"]):
                return ["INVALID_TRANSITION_ROW:" + label]
            identity = (row["path"], row["blob_sha"])
            if identity in identities:
                return ["DUPLICATE_TRANSITION_IDENTITY:" + label]
            identities.add(identity)
    old = {(x["path"], x["blob_sha"]): x for x in previous["artifacts"]}
    for row in current["artifacts"]:
        prior = old.get((row["path"], row["blob_sha"]))
        if prior is None:
            continue
        for stage, value in row["stages"].items():
            before = prior["stages"].get(stage)
            if not isinstance(before, str) or not isinstance(value, str):
                errors.append("INVALID_TRANSITION_STATE:"+row["path"]+":"+stage)
                continue
            before = STATE_ALIASES.get(before, before)
            after = STATE_ALIASES.get(value, value)
            if before not in STATE_ALIASES.values() or after not in STATE_ALIASES.values():
                errors.append("INVALID_TRANSITION_STATE:"+row["path"]+":"+stage)
                continue
            if before == "CONCLUIDO" and after != before:
                errors.append("COMPLETION_REGRESSION:"+row["path"]+":"+stage)
    return sorted(errors)

def path_identity_collisions(paths):
    """Report distinct paths that collide under Unicode case folding."""
    groups = {}
    for path in paths:
        groups.setdefault(path.casefold(), set()).add(path)
    return [sorted(group) for _, group in sorted(groups.items()) if len(group) > 1]


def pilot_relationship_diagnostics(status, pilots):
    """Report relationship coverage without inferring missing external contracts."""
    counts = Counter(x["pilot_ref"] for x in status["artifacts"])
    rows = pilots["pilots"]
    return {"pilot_count": len(rows),
            "unlinked_pilots": sorted(p["id"] for p in rows if not counts[p["id"]]),
            "without_explicit_contract_ref": sorted(p["id"] for p in rows if not p.get("contract_ref")),
            "unknown_pilot_refs": sorted(set(counts) - {p["id"] for p in rows})}


def validate(inventory, status, pilots):
    import re
    errors = []
    try:
        entries = inventory["entries"]
        if not all(isinstance(x, list) and x for x in (entries, status["artifacts"], pilots["pilots"])):
            return ["EMPTY_OR_INVALID_REGISTER"]
        if inventory.get("truncated") is True:
            errors.append("TRUNCATED_INVENTORY")
        if not re.fullmatch(r"[0-9a-f]{40}", inventory["commit"]):
            errors.append("INVALID_SOURCE_COMMIT")
        if not all(isinstance(x, dict) and isinstance(x.get("path"), str) and isinstance(x.get("type"), str) for x in entries):
            return ["INVALID_INVENTORY_ROW"]
        for x in entries:
            p = x["path"]
            if not p or "\x00" in p or "\\" in p or any(c in ("", ".", "..") for c in p.split("/")):
                errors.append("INVALID_INVENTORY_PATH:" + p)
        blobs = [x for x in entries if x["type"] == "blob"]
        if not blobs:
            errors.append("EMPTY_BLOB_INVENTORY")
        for path, count in Counter(x["path"] for x in entries).items():
            if count > 1:
                errors.append("DUPLICATE_INVENTORY_PATH:" + path)
        for x in blobs:
            p = x["path"]
            if not p or "\x00" in p or "\\" in p or any(c in ("", ".", "..") for c in p.split("/")):
                errors.append("INVALID_INVENTORY_PATH:" + p)
            if not re.fullmatch(r"[0-9a-f]{40}", x["sha"]):
                errors.append("INVALID_BLOB_SHA:" + p)
    except (KeyError, TypeError, ValueError, AttributeError) as exc:
        return ["INVALID_REGISTER:" + str(exc)]
    if errors:
        return sorted(set(errors))
    # Reject malformed downstream rows before constructing indexes.
    if not isinstance(status.get("stages"), list) or not all(isinstance(x, str) for x in status["stages"]) or len(set(status["stages"])) != len(status["stages"]):
        return ["INVALID_STATUS_STAGES"]
    for row in status["artifacts"]:
        if not isinstance(row, dict) or not all(isinstance(row.get(k), str) for k in ("path", "blob_sha", "pilot_ref", "semantic_candidate")) or not isinstance(row.get("stages"), dict):
            return ["INVALID_ARTIFACT_ROW"]
    for row in pilots["pilots"]:
        if not isinstance(row, dict) or not all(isinstance(row.get(k), str) for k in ("id", "type", "approval")) or type(row.get("source_count")) is not int or row["source_count"] < 0:
            return ["INVALID_PILOT_ROW"]
    if not isinstance(status.get("source_commit"), str) or not isinstance(pilots.get("source_commit"), str):
        return ["INVALID_SOURCE_COMMIT_REFERENCE"]
    expected = {x["path"]: x["sha"] for x in inventory["entries"] if x["type"] == "blob"}
    rows = status["artifacts"]
    actual = {x["path"]: x["blob_sha"] for x in rows}
    registry = {x["id"]: x for x in pilots["pilots"]}
    if len(actual) != len(rows): errors.append("DUPLICATE_PATH")
    if len(registry) != len(pilots["pilots"]): errors.append("DUPLICATE_PILOT")
    if actual != expected: errors.append("INVENTORY_MISMATCH")
    if status["source_commit"] != inventory["commit"] or pilots["source_commit"] != inventory["commit"]: errors.append("SOURCE_COMMIT_MISMATCH")
    counts = Counter(x["pilot_ref"] for x in rows)
    for x in rows:
        p = registry.get(x["pilot_ref"])
        if not p or p["type"] != x["semantic_candidate"]: errors.append("PILOT_MISMATCH:"+x["path"])
        if set(x["stages"]) != set(status["stages"]): errors.append("STAGE_MISMATCH:"+x["path"])
        for stage, value in x["stages"].items():
            if not isinstance(value, str) or value not in STAGE_STATES:
                errors.append("INVALID_STAGE_STATE:"+x["path"]+":"+stage)
            elif stage not in STAGE_ALLOWED or value not in STAGE_ALLOWED[stage]:
                errors.append("STAGE_STATE_NOT_ALLOWED:"+x["path"]+":"+stage)
        human = x["stages"].get("human_approval")
        if not isinstance(human, str) or human not in {"PENDING", "PENDENTE"}:
            errors.append("APPROVAL_NOT_SUPPORTED:"+x["path"])
    for key, p in registry.items():
        if counts[key] != p["source_count"]: errors.append("COUNT_MISMATCH:"+key)
        if p["approval"] not in {"PENDING", "PENDENTE"}: errors.append("APPROVAL_NOT_SUPPORTED:"+key)
    return sorted(errors)



def validate_evidence_reference(reference, root):
    """Verify repository-local file content against an explicit SHA-256 digest."""
    import hashlib
    import re
    if not isinstance(reference, str):
        return False
    match = re.fullmatch(r"file:([^#]+)#sha256:([0-9a-f]{64})", reference)
    if not match:
        return False
    relative, digest = match.groups()
    try:
        base = root.resolve()
        candidate = (base / relative).resolve()
        if Path(relative).is_absolute() or not candidate.is_relative_to(base) or not candidate.is_file():
            return False
        return hashlib.sha256(candidate.read_bytes()).hexdigest() == digest
    except (OSError, ValueError):
        return False


def validate_execution_hierarchy(active_plan, rows):
    """Validate active subordinate identities and prevent premature parent closure."""
    errors = []
    seen = set()
    canonical = {r["id"]: r for r in rows}
    def visit(parent, children, closed):
        for child in children:
            cid = child["id"]
            if not isinstance(cid, str) or not cid.startswith(parent + "-") or not cid[len(parent)+1:]:
                errors.append("INVALID_SUBACTIVITY_ID:" + str(cid))
                continue
            if cid in seen:
                errors.append("DUPLICATE_SUBACTIVITY:" + cid)
            seen.add(cid)
            state = child.get("status")
            if state not in {"PLANEJADO", "PENDENTE", "PARCIAL", "CONCLUIDO", "HOLD", "EM_EXECUCAO", "BLOQUEADO"}:
                errors.append("INVALID_SUBACTIVITY_STATE:" + cid)
            if closed and state != "CONCLUIDO":
                errors.append("OPEN_SUBACTIVITY:" + cid)
            if state == "CONCLUIDO" and not (isinstance(child.get("evidence"), list) and child["evidence"]):
                errors.append("MISSING_SUBACTIVITY_EVIDENCE:" + cid)
            visit(cid, child.get("subactivities", []) + child.get("remaining_activities", []),
                  closed or state == "CONCLUIDO")
    plans = {p["id"]: p for p in active_plan}
    for eid in sorted(set(canonical) | set(plans)):
        row = canonical.get(eid, plans.get(eid))
        closed = row.get("formal_closure_check", {}).get("status") == "CONCLUIDO"
        direct = row.get("subactivities", []) + row.get("remaining_activities", [])
        plan = plans.get(eid)
        planned = [] if plan is None or plan is row else plan.get("subactivities", []) + plan.get("remaining_activities", [])
        visit(eid, direct + planned, closed)
    return sorted(errors)


def validate_audit_opinion(row, root=None):
    """Candidate audit contract; independent provenance is not yet authenticated."""
    import re
    eid = row["id"]
    check = row["formal_closure_check"]
    opinion = check.get("audit_opinion")
    if opinion is None:
        return ["MISSING_AUDIT_OPINION:" + eid] if check["status"] == "CONCLUIDO" else []
    errors = []
    if not isinstance(opinion, dict):
        return ["INVALID_AUDIT_OPINION:" + eid]
    if opinion.get("execution_id") != eid or opinion.get("contract_version") != "0.1.0":
        errors.append("AUDIT_IDENTITY_MISMATCH:" + eid)
    if not re.fullmatch(r"[0-9a-f]{40}", str(opinion.get("audited_commit", ""))):
        errors.append("INVALID_AUDITED_COMMIT:" + eid)
    executor, auditor = opinion.get("executor_id"), opinion.get("auditor_id")
    if not isinstance(executor, str) or not executor.strip() or not isinstance(auditor, str) or not auditor.strip() or executor == auditor:
        errors.append("AUDIT_ROLE_CONFLICT:" + eid)
    expected = {c["id"] for c in check["criteria"]}
    covered = opinion.get("criterion_ids", [])
    if not isinstance(covered, list) or len(covered) != len(set(covered)) or set(covered) != expected:
        errors.append("AUDIT_COVERAGE_MISMATCH:" + eid)
    result = opinion.get("result")
    if result not in {"PASS", "FAIL", "HOLD"}:
        errors.append("INVALID_AUDIT_RESULT:" + eid)
    refs = opinion.get("evidence_refs", [])
    if result == "PASS" and (not isinstance(refs, list) or not refs or
            (root is not None and not all(validate_evidence_reference(x, root) for x in refs))):
        errors.append("AUDIT_EVIDENCE_UNVERIFIED:" + eid)
    if check["status"] == "CONCLUIDO":
        if result != "PASS" or opinion.get("blocking_findings") != []:
            errors.append("AUDIT_CLOSURE_BLOCKED:" + eid)
        errors.append("AUDIT_PROVENANCE_GATE_NOT_IMPLEMENTED:" + eid)
    return sorted(errors)

def validate_execution_mergers(rows, active_plan=()):
    plans = {p["id"]: p for p in active_plan}
    def open_children(parent):
        for child in parent.get("subactivities", []) + parent.get("remaining_activities", []):
            if child.get("status") != "CONCLUIDO":
                yield child["id"]
            yield from open_children(child)

    errors = []
    by_id = {r["id"]: r for r in rows}
    for row in rows:
        eid = row["id"]
        merger = row.get("merger")
        if row.get("status") == "MERGED":
            if not isinstance(merger, dict):
                errors.append("MISSING_MERGER:" + eid)
                continue
            target = by_id.get(merger.get("successor"))
            if not target or target["id"] <= eid or eid not in target.get("merged_from", []):
                errors.append("INVALID_MERGER_LINK:" + eid)
            if merger.get("previous_status") not in {"PARCIAL", "PLANEJADO"} or not merger.get("reason"):
                errors.append("INVALID_MERGER_HISTORY:" + eid)
            if row.get("formal_closure_check", {}).get("status") == "CONCLUIDO":
                errors.append("MERGER_FALSE_CLOSURE:" + eid)
        elif merger:
            errors.append("MERGER_STATUS_MISMATCH:" + eid)
        sources = row.get("merged_from", [])
        if len(sources) != len(set(sources)):
            errors.append("DUPLICATE_MERGER_SOURCE:" + eid)
        for source in sources:
            original = by_id.get(source, {})
            if original.get("status") != "MERGED" or original.get("merger", {}).get("successor") != eid:
                errors.append("INVALID_MERGER_SOURCE:" + eid + ":" + source)
        if sources and row.get("formal_closure_check", {}).get("status") == "CONCLUIDO":
            for source in sources:
                original = by_id.get(source, {})
                for criterion in original.get("formal_closure_check", {}).get("criteria", []):
                    if criterion.get("status") not in {"APROVADO", "NAO_APLICAVEL"}:
                        errors.append("OPEN_INHERITED_CRITERION:" + eid + ":" + source + ":" + criterion["id"])
                for child_id in sorted(set(open_children(original)) | set(open_children(plans.get(source, {})))):
                    errors.append("OPEN_INHERITED_SUBACTIVITY:" + eid + ":" + child_id)
            # Fail closed until inherited evidence and audit provenance are verified.
            errors.append("MERGER_INHERITED_CLOSURE_GATE_PENDING:" + eid)
    return errors


def validate_execution_closure(ledger, root=None):
    """Structural gate; evidence authenticity and historical transitions are separate controls."""
    errors = []
    entries = ledger["entries"]
    # The active snapshot resolver depends on a strictly ordered execution ledger.
    execution_ids = [e["id"] for e in entries]
    if any(not isinstance(eid, str) or len(eid) != 11 or
           not eid.startswith("EXEC-") or not eid[5:].isascii() or
           not eid[5:].isdigit() or int(eid[5:]) == 0 for eid in execution_ids):
        return ["INVALID_EXECUTION_ID"]
    if execution_ids != sorted(execution_ids):
        errors.append("EXECUTION_LEDGER_ORDER")
    # Historical plans are snapshots, not independent execution identities.
    # The latest published plan is authoritative for not-yet-started executions.
    snapshots = [e["completion_plan"]["items"] for e in entries
                 if "completion_plan" in e]
    active_plan = snapshots[-1] if snapshots else []
    plan_ids = [p["id"] for p in active_plan]
    if len(plan_ids) != len(set(plan_ids)):
        errors.append("DUPLICATE_ACTIVE_PLAN_EXECUTION")
    executed = {x["id"]: x for x in entries}
    for p in active_plan:
        if p["id"] in executed and p.get("status") != executed[p["id"]].get("status"):
            errors.append("ACTIVE_PLAN_STATUS_MISMATCH:" + p["id"])
    executed_ids = {x["id"] for x in entries}
    plans = [p for p in active_plan if p["id"] not in executed_ids]
    rows = entries + plans
    errors += validate_execution_hierarchy(active_plan, rows)
    errors += validate_execution_mergers(rows, active_plan)
    ids = [e["id"] for e in rows]
    if len(ids) != len(set(ids)):
        errors.append("DUPLICATE_EXECUTION")
    if not {f"EXEC-{n:06d}" for n in range(1, 63)} <= set(ids):
        errors.append("MISSING_BASELINE_EXECUTION")
    required = {f"CHK-{n:02d}" for n in range(1, 14)}
    for row in rows:
        eid = row["id"]
        check = row.get("formal_closure_check")
        if not isinstance(check, dict):
            errors.append("MISSING_CLOSURE_CHECK:" + eid)
            continue
        errors += validate_audit_opinion(row, root)
        criteria = check.get("criteria", [])
        keys = [c["id"] for c in criteria]
        if len(keys) != len(set(keys)) or not required <= set(keys):
            errors.append("INVALID_CRITERIA_COVERAGE:" + eid)
        if check.get("status") not in {"PENDENTE_VALIDACAO", "PARCIAL", "CONCLUIDO", "HOLD"}:
            errors.append("INVALID_CLOSURE_STATUS:" + eid)
        for c in criteria:
            state = c.get("status")
            if state not in {"PENDENTE", "PARCIAL", "APROVADO", "NAO_APLICAVEL"}:
                errors.append("INVALID_CRITERION_STATUS:" + eid)
            if state == "APROVADO" and not (isinstance(c.get("evidence"), list) and c["evidence"] and all(isinstance(x, str) and x.strip() for x in c["evidence"])):
                errors.append("MISSING_CRITERION_EVIDENCE:" + eid + ":" + c["id"])
            if state == "APROVADO" and root is not None and not (
                    isinstance(c.get("evidence"), list) and c["evidence"] and
                    all(validate_evidence_reference(x, root) for x in c["evidence"])):
                errors.append("UNVERIFIED_CRITERION_EVIDENCE:" + eid + ":" + c["id"])
            if state == "NAO_APLICAVEL" and not str(c.get("justification") or "").strip():
                errors.append("MISSING_NA_JUSTIFICATION:" + eid + ":" + c["id"])
            if check.get("status") == "CONCLUIDO" and state not in {"APROVADO", "NAO_APLICAVEL"}:
                errors.append("PREMATURE_FORMAL_CLOSURE:" + eid)
        if row.get("status") == "CONCLUIDO" and check.get("status") != "CONCLUIDO":
            errors.append("PREMATURE_EXECUTION_CLOSURE:" + eid)
    return sorted(errors)


def main():
    root = Path(__file__).resolve().parents[1]
    def load(path): return json.loads((root / path).read_text(encoding="utf-8"))
    try:
        errors = validate(load("MAIN-INVENTORY.json"), load(latest(root, "artifact-work-status")), load(latest(root, "pilot-registry")))
        errors += validate_execution_closure(load("registers/execution/r.e.execution-ledger.register.json"), root)
        import sys
        relationships = pilot_relationship_diagnostics(load(latest(root, "artifact-work-status")), load(latest(root, "pilot-registry")))
        print(json.dumps({"control":"PILOT_RELATIONSHIP_COVERAGE", "status":"HOLD" if any(relationships[k] for k in ("unlinked_pilots", "without_explicit_contract_ref", "unknown_pilot_refs")) else "PASS", **relationships}), file=sys.stderr)
        collisions = path_identity_collisions(x["path"] for x in load("MAIN-INVENTORY.json")["entries"] if x["type"] == "blob")
        print(json.dumps({"control":"PATH_CASE_COLLISION","status":"HOLD" if collisions else "PASS","groups":collisions}), file=sys.stderr)
    except (KeyError, TypeError, ValueError, OSError, AttributeError) as exc:
        errors = ["INVALID_REGISTER:"+str(exc)]
    print(json.dumps({"status":"FAIL" if errors else "PASS_CANDIDATE_RECONCILIATION","errors":errors,"approval":"NOT_INFERRED"}))
    return int(bool(errors))

if __name__ == "__main__":
    raise SystemExit(main())
