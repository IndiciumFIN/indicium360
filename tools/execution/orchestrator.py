"""Read-only execution batch; no formal closure or publication authority."""
import json
import importlib.util
import re
import tempfile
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

def inventory_kernel_binding(root, inventory):
    """Bind inventory and Kernel interfaces by identity, without qualifying behavior."""
    from tools.program.ci_impact import kernel_contract

    source = inventory.get("source_commit")
    inventory_digest = inventory.get("candidate_inventory_digest")
    if not isinstance(source, str) or not re.fullmatch(r"[0-9a-f]{40}", source):
        raise ValueError("INVALID_INVENTORY_SOURCE_COMMIT")
    if not isinstance(inventory_digest, str) or not re.fullmatch(r"[0-9a-f]{64}", inventory_digest):
        raise ValueError("INVALID_INVENTORY_DIGEST")

    contract = kernel_contract(root)
    contract_status = contract.get("status")
    contract_fingerprint = contract.get("fingerprint")
    qualified_contract = (
        contract_status == "CANDIDATE"
        and isinstance(contract_fingerprint, str)
        and bool(re.fullmatch(r"[0-9a-f]{64}", contract_fingerprint))
    )
    identity = {
        "current_position": {
            "source_commit": source,
            "candidate_inventory_digest": inventory_digest,
        },
        "kernel_contract": {
            "status": contract_status,
            "fingerprint": contract_fingerprint,
        },
    }
    binding_fingerprint = digest_bytes(
        json.dumps(identity, sort_keys=True, separators=(",", ":")).encode("utf-8")
    )
    return {
        "status": "CANDIDATE_BINDING_NOT_QUALIFIED" if qualified_contract else "HOLD_KERNEL_CONTRACT",
        "identity": identity,
        "fingerprint": binding_fingerprint,
        "required_execution": "FULL",
        "semantic_qualification": False,
        "skip_authorized": False,
        "formal_closure": False,
        "canonical_writeback": False,
    }


def branch_inventory(ledger, plan):
    """Enumerate complete pinned Git trees; disposition remains subject to review."""
    checkpoint = next(x for x in plan["items"] if x["id"] == "EXEC-000069").get("implementation_checkpoint", {})
    heads = checkpoint.get("branch_census", {}).get("heads", {})
    if not heads:
        return {"status": "HOLD_NO_BRANCH_CENSUS"}
    heads = {k: v for k, v in heads.items() if k not in ('main', 'refs/heads/main')}
    heads['ChuchuBeleza'] = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
    trees, missing = {}, []
    for branch, sha in sorted(heads.items()):
        try:
            raw = subprocess.check_output(["git", "ls-tree", "-r", "-z", "--full-tree", sha], cwd=ROOT, stderr=subprocess.PIPE)
        except subprocess.CalledProcessError:
            missing.append(branch)
            continue
        rows = {}
        for entry in raw.split(b"\x00"):
            if not entry:
                continue
            meta, path = entry.split(b"\t", 1)
            mode, kind, oid = meta.decode("ascii").split()
            rows[path.decode("utf-8", "surrogateescape")] = {"mode": mode, "type": kind, "oid": oid}
        trees[branch] = rows
    main_sha = heads.get("ChuchuBeleza")
    histories = {}
    if main_sha and "ChuchuBeleza" in trees:
        for branch, sha in sorted(heads.items()):
            if branch in missing:
                continue
            try:
                raw = subprocess.check_output(["git", "rev-list", "--left-right", main_sha + "..." + sha], cwd=ROOT, stderr=subprocess.PIPE, text=True)
                histories[branch] = {"target_only": [x[1:] for x in raw.splitlines() if x.startswith("<")],
                                     "branch_only": [x[1:] for x in raw.splitlines() if x.startswith(">")]}
            except subprocess.CalledProcessError:
                histories[branch] = {"status": "HOLD_HISTORY_UNAVAILABLE"}
    main = trees.get("ChuchuBeleza", {})
    occurrences = []
    for branch, rows in trees.items():
        for path, identity in sorted(rows.items()):
            disposition = ("PRESERVE_TARGET" if branch == "ChuchuBeleza" else
                           "HOLD_TARGET_UNAVAILABLE" if "ChuchuBeleza" not in trees else
                           "DUPLICATE_CANDIDATE" if main.get(path) == identity else
                           "HOLD_DIVERGENT" if path in main else "HOLD_EXCLUSIVE")
            occurrences.append({"branch": branch, "path": path, **identity, "disposition": disposition})
    return {"heads": heads, "missing": missing, "counts": {k: len(v) for k,v in trees.items()},
            "occurrences": occurrences, "histories": histories, "status": "HOLD_MISSING_TREE" if missing else "INVENTORY_COMPLETE_REVIEW_REQUIRED"}

def inventory_diagnostics():
    """Compare pinned source and candidate trees without mutating either."""
    source = "f370583a225b0a305b173b7268484c767cb8e85d"
    # Load the exact existing inventory implementation from the pinned source.
    with tempfile.TemporaryDirectory() as temp:
        script = Path(temp) / "current_position.py"
        script.write_bytes(subprocess.check_output(
            ["git", "show", source + ":efx/tools/normalizacao/current_position.py"], cwd=ROOT))
        spec = importlib.util.spec_from_file_location("efx_pinned_position", script)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        def tree(ref):
            position = module.position(ROOT, ref, namespace="")
            return {e["path"]: e["sha"] for e in position["entries"] if e["type"] == "blob"}
        left, right = tree(source), tree("HEAD")
    groups = defaultdict(list)
    for label, rows in (("source", left), ("candidate", right)):
        for path, sha in rows.items():
            groups[sha].append({"tree": label, "path": path})
    report = {"source_commit": source, "source_count": len(left),
              "candidate_count": len(right), "overlap": sorted(left.keys() & right.keys()),
              "duplicate_groups": {k:v for k,v in groups.items() if len(v)>1},
              "candidate_inventory_digest": digest_bytes(json.dumps(right, sort_keys=True).encode()),
              "disposition": "DIAGNOSTIC_ONLY"}
    report["kernel_binding"] = inventory_kernel_binding(ROOT, report)
    return report

def reconciliation_diagnostics(ledger, plan):
    """Derive counts and candidate reference coverage without changing canonical records."""
    from collections import Counter
    ids = [row["id"] for row in plan["items"]]
    counts = dict(Counter(row["status"] for row in plan["items"]))
    open_count = sum(counts.get(k, 0) for k in ("PARCIAL", "PLANEJADO", "PENDENTE", "EM_EXECUCAO"))
    queue = plan.get("document_review_queue", {})
    findings = queue.get("findings", []) + queue.get("third_round", {}).get("findings", []) + queue.get("fourth_round", {}).get("findings", [])
    known = set(ids) | {row["id"] for row in ledger.get("entries", [])}
    orphan_refs = []
    for row in plan["items"]:
        for field in ("dependencies", "reuse_execution_refs", "merged_from"):
            for ref in row.get(field, []):
                if ref not in known:
                    orphan_refs.append({"execution": row["id"], "field": field, "ref": ref})
    unknown = sorted({ref for f in findings for ref in f.get("candidate_refs", []) if ref not in known})
    return {"status_counts": counts, "open_by_status": open_count,
            "declared_remaining": plan["remaining"], "remaining_delta": plan["remaining"] - open_count,
            "duplicate_execution_ids": sorted(k for k,v in Counter(ids).items() if v > 1),
            "findings_count": len(findings), "unmapped_findings": sorted(f["id"] for f in findings if not f.get("candidate_refs")),
            "unknown_execution_refs": unknown,
            "orphan_execution_refs": orphan_refs,
            "disposition": "CANDIDATE_ONLY", "ledger_version": ledger["version"]}

def candidate_remaining_patch(plan, diagnostics):
    """Return a guarded proposal; never rewrite historical counts automatically."""
    if any(diagnostics.get(k) for k in ("duplicate_execution_ids", "unknown_execution_refs", "unmapped_findings", "orphan_execution_refs")):
        return {"status": "HOLD_INVALID_REFERENCES", "operations": []}
    if diagnostics["remaining_delta"] == 0:
        return {"status": "NO_CHANGE", "operations": []}
    return {"status": "REVIEW_REQUIRED", "operations": [
        {"op": "test", "path": "/remaining", "value": plan["remaining"]},
        {"op": "replace", "path": "/remaining", "value": diagnostics["open_by_status"]}
    ], "target": "active completion_plan", "reason": "Historical counter semantics require reconciliation under EXEC-073"}

REGISTER_POINTERS = (
    ("planning/p.m.master-plan.plan.json", ("active_execution_plan",)),
    ("registers/work-status/r.w.artifact-work-status.register.json", ("checkpoint", "active_execution_plan")),
    ("registers/r.r.register-reconciliation.register.json", ("active_plan_reconciliation",)),
    ("audit/au.r.control-reuse-assessment.report.json", ("active_plan_reconciliation",)),
)

def active_ledger_identity(root, ledger):
    """Resolve the committed Ledger content without binding to moving HEAD."""
    root = Path(root)
    relative = LEDGER.relative_to(ROOT).as_posix()
    raw = (root / relative).read_bytes()
    if json.loads(raw) != ledger:
        raise ValueError("LEDGER_CONTENT_MISMATCH")
    def git(*args):
        return subprocess.check_output(["git", *args], cwd=root).strip()
    blob = git("rev-parse", "HEAD:" + relative).decode("ascii")
    if git("hash-object", "--", relative).decode("ascii") != blob:
        raise ValueError("UNCOMMITTED_LEDGER_CONTENT")
    commit = git("log", "-1", "--format=%H", "HEAD", "--", relative).decode("ascii")
    if git("rev-parse", commit + ":" + relative).decode("ascii") != blob:
        raise ValueError("LEDGER_COMMIT_BLOB_MISMATCH")
    return {"commit": commit, "blob_sha": blob, "version": ledger["version"]}


def register_candidates(root, ledger, plan, diagnostics):
    """Produce guarded field-level proposals for existing derived pointers."""
    from tools.efx.counter import expanded_formal_plan
    formal_plan = expanded_formal_plan(ledger, plan) if plan.get("items") else None
    proposals = []
    for path, keys in REGISTER_POINTERS:
        raw = (root / path).read_bytes()
        obj = json.loads(raw)
        pointer = obj
        for key in keys:
            pointer = pointer[key]
        desired = {"status_counts": diagnostics["status_counts"]}
        if formal_plan is not None:
            desired["formal_plan"] = formal_plan
        if "open_by_status" in diagnostics and "declared_remaining" in diagnostics:
            desired.update(open_by_status=diagnostics["open_by_status"],
                           declared_remaining=diagnostics["declared_remaining"])
            if isinstance(pointer.get("remaining"), dict):
                desired["remaining"] = dict(pointer["remaining"],
                    declared=diagnostics["declared_remaining"],
                    open_by_status=diagnostics["open_by_status"],
                    delta=diagnostics["declared_remaining"] - diagnostics["open_by_status"])
        desired["version" if keys[-1] == "active_execution_plan" else "ledger_version"] = ledger["version"]
        ids = [row["id"] for row in plan.get("items", [])]
        if ids and "execution_ids" in pointer and sorted(pointer["execution_ids"]) != sorted(ids):
            desired["execution_ids"] = ids
        prefix = "/" + "/".join(keys)
        operations = []
        for key, value in desired.items():
            if key in pointer and pointer[key] != value:
                operations.extend([{"op":"test","path":prefix+"/"+key,"value":pointer[key]},
                                   {"op":"replace","path":prefix+"/"+key,"value":value}])
            elif key not in pointer:
                operations.append({"op":"add","path":prefix+"/"+key,"value":value})
        proposals.append({"path":path,"input_sha256":digest_bytes(raw),"operations":operations})
    return proposals

def validate_register_candidate(raw, proposal):
    """Apply only supported pointer operations in memory; reject stale input."""
    if digest_bytes(raw) != proposal["input_sha256"]:
        raise ValueError("STALE_INPUT")
    obj = json.loads(raw)
    allowed = dict(REGISTER_POINTERS)[proposal["path"]]
    tested = set()
    for op in proposal["operations"]:
        parts = tuple(op["path"].strip("/").split("/"))
        if parts[:-1] != allowed or parts[-1] not in {"status_counts", "version", "ledger_version", "open_by_status", "declared_remaining", "remaining", "formal_plan", "execution_ids"}:
            raise ValueError("UNAUTHORIZED_FIELD")
        parent = obj
        for key in parts[:-1]:
            parent = parent[key]
        key = parts[-1]
        if key == "formal_plan" and op["op"] != "test":
            from tools.efx.counter import validate_expanded_formal_plan
            validate_expanded_formal_plan(op.get("value"))
        if key == "remaining" and op["op"] != "test":
            previous = parent.get(key)
            proposed = op.get("value")
            fields = {"declared", "open_by_status", "delta"}
            if not isinstance(previous, dict) or not isinstance(proposed, dict):
                raise ValueError("INVALID_REMAINING_STRUCTURE")
            if {k:v for k,v in previous.items() if k not in fields} != {k:v for k,v in proposed.items() if k not in fields}:
                raise ValueError("UNAUTHORIZED_REMAINING_METADATA")
            if any(type(proposed.get(k)) is not int for k in fields) or proposed["declared"] < 0 or proposed["open_by_status"] < 0 or proposed["delta"] != proposed["declared"] - proposed["open_by_status"]:
                raise ValueError("INVALID_REMAINING_COUNTERS")
        if op["op"] == "test":
            if key not in parent or parent[key] != op["value"]:
                raise ValueError("PRECONDITION_FAILED")
            tested.add(parts)
        elif op["op"] == "replace" and parts in tested:
            parent[key] = op["value"]
            tested.remove(parts)
        elif op["op"] == "add" and key not in parent:
            parent[key] = op["value"]
        else:
            raise ValueError("UNSUPPORTED_OPERATION")
    return obj

def validate_candidate_batch(root, proposals):
    """Validate all candidate patches before publication and report actual changes."""
    validated = []
    seen = set()
    for proposal in proposals:
        path = proposal["path"]
        if path in seen:
            raise ValueError("DUPLICATE_CANDIDATE_PATH")
        seen.add(path)
        raw = (root / path).read_bytes()
        updated = validate_register_candidate(raw, proposal)
        encoded = json.dumps(updated, sort_keys=True).encode()
        validated.append({"path": path, "input_sha256": digest_bytes(raw),
                          "result_sha256": digest_bytes(encoded),
                          "changed": updated != json.loads(raw),
                          "operation_count": len(proposal["operations"])})
    return validated

def materialize_candidate_batch(root, proposals):
    """Prepare exact candidate bytes without modifying the working tree."""
    validated = validate_candidate_batch(root, proposals)
    outputs = []
    for proposal, evidence in zip(proposals, validated):
        raw = (root / proposal["path"]).read_bytes()
        updated = validate_register_candidate(raw, proposal)
        if not evidence["changed"]:
            continue
        encoded = (json.dumps(updated, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
        # Re-derive the permitted operations from the resulting document.
        # Every requested final value must already be present after application.
        for op in proposal["operations"]:
            if op["op"] not in {"add", "replace"}:
                continue
            value = updated
            for part in op["path"].strip("/").split("/"):
                value = value[part]
            if value != op["value"]:
                raise ValueError("CANDIDATE_POSTCONDITION_FAILED")
        if json.loads(encoded) != updated:
            raise ValueError("CANDIDATE_SERIALIZATION_FAILED")
        outputs.append({"path": proposal["path"],
                        "input_sha256": evidence["input_sha256"],
                        "output_sha256": digest_bytes(encoded),
                        "content": encoded.decode("utf-8")})
    return {"mode": "CANDIDATE_ONLY", "publication": "DISABLED", "files": outputs}

def stage_candidate_batch(root, batch):
    """Exercise actual file writes in an isolated temporary directory."""
    from pathlib import Path
    from tempfile import TemporaryDirectory
    import os
    evidence = []
    pointers = dict(REGISTER_POINTERS)
    snapshots = {path: (root / path).read_bytes() for path in pointers}
    paths = [item["path"] for item in batch["files"]]
    if len(paths) != len(set(paths)):
        raise ValueError("DUPLICATE_STAGE_PATH")
    with TemporaryDirectory(prefix="efx-reconciliation-") as directory:
        staging = Path(directory)
        for item in batch["files"]:
            path = item["path"]
            if path not in dict(REGISTER_POINTERS):
                raise ValueError("UNAUTHORIZED_STAGE_PATH")
            if digest_bytes(snapshots[path]) != item["input_sha256"]:
                raise ValueError("STALE_INPUT")
            payload = item["content"].encode("utf-8")
            if digest_bytes(payload) != item["output_sha256"]:
                raise ValueError("INVALID_OUTPUT_HASH")
            target = staging / path
            target.parent.mkdir(parents=True, exist_ok=True)
            temporary = target.with_name(target.name + ".tmp")
            with temporary.open("xb") as stream:
                stream.write(payload)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, target)
            actual = digest_bytes(target.read_bytes())
            if actual != item["output_sha256"]:
                raise ValueError("STAGED_HASH_MISMATCH")
            evidence.append({"path": path, "sha256": actual, "bytes": len(payload)})
        # Include unchanged inputs so the second pass covers every pointer.
        for path, _ in REGISTER_POINTERS:
            target = staging / path
            if not target.exists():
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(snapshots[path])
        ledger_path = Path(root) / LEDGER.relative_to(ROOT)
        ledger_raw = ledger_path.read_bytes()
        ledger = json.loads(ledger_raw)
        from tools.efx.counter import resolve_plan
        reference = json.loads((staging / REGISTER_POINTERS[0][0]).read_bytes())["active_execution_plan"]
        plan = resolve_plan(ledger, reference)
        if plan is None:
            raise ValueError("ACTIVE_PLAN_MISSING")
        replay = register_candidates(staging, ledger, plan,
                                     reconciliation_diagnostics(ledger, plan))
        if any(p["operations"] for p in replay):
            raise ValueError("RECONCILIATION_NOT_IDEMPOTENT")
        post_write = verify_published_batch(staging, batch)
        if ledger_path.read_bytes() != ledger_raw or any((root / path).read_bytes() != raw for path, raw in snapshots.items()):
            raise ValueError("CONCURRENT_INPUT_CHANGE")
        return {"mode": "TEMPORARY_STAGE", "publication": "DISABLED",
                "files": evidence, "replay_operation_count": 0, "post_write_verification": post_write}

def verify_published_batch(root, batch):
    """Verify exact published bytes against the approved candidate manifest."""
    expected = {}
    for item in batch["files"]:
        path = item["path"]
        if path not in dict(REGISTER_POINTERS) or path in expected:
            raise ValueError("INVALID_PUBLICATION_SCOPE")
        expected[path] = item["output_sha256"]
    actual = {path: digest_bytes((root / path).read_bytes()) for path in expected}
    if actual != expected:
        raise ValueError("POST_PUBLICATION_HASH_MISMATCH")
    return {"verified_files": actual, "scope": "BYTE_INTEGRITY_ONLY",
            "independent_audit": "NOT_INFERRED"}

def functional_case_inventory():
    """Adapt supplied candidate inventory to immutable canonical Git data."""
    from collections import Counter
    source = "f370583a225b0a305b173b7268484c767cb8e85d"
    result = {}
    for gate, environments in (("g2", {"E01", "E02"}), ("g3", {"E01", "E02"}), ("g4", {"E03", "E04"})):
        path = "efx/gestao/registros/" + gate + "_casos.json"
        raw = subprocess.check_output(["git", "show", source + ":" + path], cwd=ROOT)
        rows = json.loads(raw)
        ids = [row.get("Caso ID", row.get("id")) for row in rows]
        counts = Counter(row.get("Ambiente", row.get("ambiente")) for row in rows)
        if not rows or any(not isinstance(x, str) or not x for x in ids) or len(ids) != len(set(ids)) or set(counts) != environments:
            raise ValueError("Invalid functional inventory: " + gate)
        result[gate.upper()] = {"counts": dict(counts), "total": len(ids), "sha256": digest_bytes(raw), "path": path}
    return {"source_commit": source, "gates": result, "status": "INVENTORY_ONLY_NOT_CERTIFIED"}

def candidate_activity_templates():
    """Generate unfilled evidence templates from supplied 27-activity package."""
    criteria = [["A-E04-02","11 riscos: decisão, parecer, responsável, evidência"],["A-E04-03","CTX-004: liberar ou descartar com justificativa"],["A-E04-04","G1: aprovação independente"],["A-E05-02","E01/E02: sistema, build, idioma, layout, arquivo sintético"],["A-E05-03","G2 E01: 27 casos"],["A-E05-04","G2 E02: 27 casos"],["A-E05-05","G2: 54 PASSOU e aprovação independente"],["A-E06-01","G3 E01: 73 casos"],["A-E06-02","G3 E02: 73 casos"],["A-E06-03","G3: 146 PASSOU e aprovação independente"],["A-E07-01","E03/E04: sistema, build, idioma, layout"],["A-E07-02","G4 E03: 73 casos"],["A-E07-03","G4 E04: 73 casos"],["A-E07-04","G4: exceções e decisão explícita"],["A-E08-02","Leitor de tela: fluxo, navegador, versão, falhas"],["A-E08-03","Contraste, zoom 200%, telas móveis e reteste"],["A-E08-04","Corrigir falhas reais e retestar; medir desempenho"],["A-E10-01","Privacidade: decisão sobre buscas sem resultado"],["A-E10-02","Versão, aprovador, canal, prazo, responsável incidentes"],["A-E10-03","Restaurar revisão aprovada, medir RTO/RPO"],["A-E10-04","Matriz derivada dos registros aprovados"],["A-E10-05","Pré-voo release.py e decisão humana"],["A-E11-01","Demanda e direitos por coleção"],["A-E11-02","FX01 FX02 PQ01 PQ02 no Excel real"],["A-E12-02","38 itens REVIEWED por revisor distinto"],["A-E12-03","38 exemplos Windows versus Linux"],["A-E12-04","Fonte única SMART/EFX/FAMILIAR e FINANCE_EXTENSION"]]
    if len(criteria) != 27 or len({row[0] for row in criteria}) != 27:
        raise ValueError("Candidate activity identity mismatch")
    return {"source": "EFX_Candidato_27_Atividades_v0.1.0.zip",
            "status": "TEMPLATES_ONLY_NOT_EVIDENCE",
            "templates": [{"activity_id": aid, "criterion": criterion,
                           "status": "PENDING", "executor": None, "reviewer": None,
                           "decision": None, "evidence": [], "notes": None}
                          for aid, criterion in criteria]}

def candidate_projections():
    """Validate supplied projection contract against the pinned source."""
    import importlib.util
    import tempfile
    from pathlib import Path
    import os
    source = "f370583a225b0a305b173b7268484c767cb8e85d"
    origin = os.environ.get('EFX_PROJECTION_REPO') or ROOT
    expected = {
        "finance_python_core_catalog.v1.0.0.json": "c24fba08c4c1d0269090d1fb2527a44ababc5370",
        "projections.py": "4b101df8a13ffadb24854c60e20f740351c191ef",
    }
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        for name in ("projections.py", "finance_python_core_catalog.v1.0.0.json"):
            specification = source + ":efx/products/python/" + name
            actual = subprocess.check_output(["git", "rev-parse", specification], cwd=origin, text=True).strip()
            if actual != expected[name]:
                raise ValueError("PROJECTION_SOURCE_MISMATCH")
            raw = subprocess.check_output(["git", "cat-file", "blob", actual], cwd=origin)
            (root / name).write_bytes(raw)
        spec = importlib.util.spec_from_file_location("efx_pinned_projections", root / "projections.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        data = mod.load_catalog()
        ids = [x["canonical_id"] for x in data["items"]]
        if len(ids) != 38 or len(set(ids)) != 38:
            raise ValueError("Core identity mismatch")
        for mode in ("SMART", "EFX", "FAMILIAR"):
            result = mod.project(mode, data)
            if [x["canonical_id"] for x in result["items"]] != ids:
                raise ValueError("Projection drift: " + mode)
            if any(x["source_layer"] != "CORE_EXTRACTED" for x in result["items"]):
                raise ValueError("Core layer drift: " + mode)
            if any(x["source_layer"] != "FINANCE_EXTENSION" or x.get("status") != "BACKLOG" for x in result["extensions"]):
                raise ValueError("Extension leak: " + mode)
        return {"source_commit": source, "core": 38, "modes": 3,
                "status": "CANDIDATE_CHECK_PASS_NOT_CERTIFIED"}

def candidate_compatibility():
    """Read pinned gate decisions; never infer approval or publish compatibility."""
    source = "f370583a225b0a305b173b7268484c767cb8e85d"
    def read(name):
        return json.loads(subprocess.check_output(
            ["git", "show", source + ":efx/gestao/registros/" + name], cwd=ROOT))
    gates = read("gates.json")
    ids = [row["Gate"] for row in gates]
    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate gate")
    approved = {row["Gate"] for row in gates if row.get("Status") == "APROVADO"
                and row.get("Aprovação") and row.get("Evidência")}
    rows = []
    if not approved.intersection({"G2", "G3", "G4"}):
        return {"source_commit": source, "rows": rows, "approved_gates": sorted(approved),
                "status": "HOLD_NO_APPROVED_FUNCTIONAL_GATE"}
    inventory = functional_case_inventory()
    if inventory["source_commit"] != source:
        raise ValueError("Compatibility source mismatch")
    for gate, record in inventory["gates"].items():
        envs = sorted(record["counts"])
        if gate not in approved:
            continue
        cases = read(gate.lower() + "_casos.json")
        for env in envs:
            selected = [x for x in cases if x.get("Ambiente", x.get("ambiente")) == env]
            case_ids = [x.get("Caso ID", x.get("id")) for x in selected]
            expected = record["counts"][env]
            if len(case_ids) != expected or len(set(case_ids)) != expected or not all(case_ids):
                raise ValueError("Compatibility inventory mismatch")
            rows.extend({"gate": gate, "environment": env, "id": x.get("Caso ID", x.get("id")),
                         "shortcut": x.get("Atalho ID", x.get("atalho"))} for x in selected)
    return {"source_commit": source, "rows": rows, "approved_gates": sorted(approved),
            "status": "CANDIDATE_ONLY" if rows else "HOLD_NO_APPROVED_FUNCTIONAL_GATE"}

def dependency_diagnostics(ledger, plan):
    """Adapt candidate graph to active and historical execution identities."""
    rows = {row["id"]: row for row in ledger["entries"] + plan["items"]}
    edges = {key: row.get("dependencies", []) for key, row in rows.items()}
    visiting, done, cycles, unresolved = set(), set(), [], []
    def visit(key, trail):
        if key in visiting:
            cycles.append(trail[trail.index(key):] + [key])
            return
        if key in done:
            return
        visiting.add(key)
        for dep in edges[key]:
            if not isinstance(dep, str) or dep not in rows:
                unresolved.append([key, dep])
            else:
                visit(dep, trail + [key])
        visiting.remove(key)
        done.add(key)
    for key in sorted(rows):
        visit(key, [])
    active = []
    for row in plan["items"]:
        if row["status"] not in {"PARCIAL", "PLANEJADO", "PENDENTE", "EM_EXECUCAO"}:
            continue
        active.append({"id": row["id"], "status": row["status"],
                       "dependencies": edges[row["id"]],
                       "dependency_states": [{"id": dep, "status": rows[dep].get("status", "UNKNOWN")}
                                             for dep in edges[row["id"]] if isinstance(dep, str) and dep in rows],
                       "disposition": "REVIEW_REQUIRED"})
    return {"cycles": cycles, "unresolved": unresolved, "active": active,
            "publication": "DISABLED", "formal_approval": "NOT_INFERRED"}


def downstream_impact(edges, changed):
    """Executions reached by a change. Shadow only: nothing is approved."""
    affected = set(changed)
    while True:
        grown = affected | {key for key, deps in edges.items() if affected.intersection(deps)}
        if grown == affected:
            return sorted(affected)
        affected = grown

def historical_candidate_evidence(ledger):
    """Adapt EFX_Dossie_001_049 candidate; immutable Git evidence only."""
    import re
    reports = []
    def refs(value, path=()):
        if isinstance(value, dict):
            for key, item in value.items():
                if key not in {"completion_plan", "formal_closure_check", "historical_reconciliation"}:
                    yield from refs(item, path + (key,))
        elif isinstance(value, str) and path and (path[-1] == "commit" or path[-1].endswith("_commit")) and re.fullmatch(r"[0-9a-f]{40}", value):
            yield ".".join(path), value
    entries = [e for e in ledger["entries"] if 1 <= int(e["id"].split("-")[-1]) <= 49]
    if sorted(int(e["id"].split("-")[-1]) for e in entries) != list(range(1, 50)):
        raise ValueError("INVALID_HISTORICAL_POPULATION")
    for entry in entries:
        evidence = []
        for role, sha in refs(entry):
            try:
                actual = subprocess.check_output(["git", "rev-parse", sha + "^{commit}"], cwd=ROOT, timeout=60).decode().strip()
                if actual != sha:
                    raise ValueError("COMMIT_IDENTITY_MISMATCH")
                raw = subprocess.check_output(["git", "diff-tree", "--root", "--no-commit-id", "--name-status", "-r", "-z", sha], cwd=ROOT, timeout=60)
                evidence.append({"role": role, "commit": sha, "sha256": digest_bytes(raw), "changes": raw.decode().strip("\\0").split("\\0") if raw else [], "status": "LOCATED"})
            except (subprocess.SubprocessError, ValueError) as exc:
                evidence.append({"role": role, "commit": sha, "status": "MISSING", "error": str(exc)})
        reports.append({"id": entry["id"], "references": evidence, "criteria": entry.get("formal_closure_check", {}).get("criteria", []), "status": "REVIEW_REQUIRED"})
    return reports

def candidate_closure_criteria(ledger, plan):
    """Adapt EXEC38 candidate criterion census; never infer approval."""
    population = {}
    for rows in (ledger["entries"], plan["items"]):
        seen = set()
        for row in rows:
            eid = row["id"]
            if eid in seen:
                raise ValueError("DUPLICATE_EXECUTION_ID:" + eid)
            seen.add(eid)
            population[eid] = {**population.get(eid, {}), **row}
    output = []
    for eid, source in sorted(population.items()):
        criteria = source.get("formal_closure_check", {}).get("criteria", [])
        ids = [c["id"] for c in criteria]
        output.append({"id": eid, "missing": sorted({f"CHK-{i:02}" for i in range(1,14)} - set(ids)),
                       "duplicates": len(ids)-len(set(ids)),
                       "open": [c["id"] for c in criteria if c.get("status") not in {"APROVADO","NAO_APLICAVEL"}],
                       "unsubstantiated": [c["id"] for c in criteria if c.get("status") == "APROVADO" and not c.get("evidence")],
                       "criteria": criteria, "formal_closure": False})
    return output

def validate_functional_evidence_batch(expected, rows, folder):
    """Adapt 27-activity candidate evidence checks; no certification inferred."""
    from pathlib import Path
    import re
    root = Path(folder).resolve()
    expected = list(expected)
    ids = [row["id"] for row in rows]
    # An absent case inventory or repeated expected identity must not pass
    # simply because sets collapse duplicates or both sides are empty.
    if (not expected or any(not isinstance(x, str) or not x.strip() for x in expected + ids)
            or len(expected) != len(set(expected)) or len(ids) != len(set(ids))
            or set(ids) != set(expected)):
        raise ValueError("FUNCTIONAL_CASE_COVERAGE_MISMATCH")
    for row in rows:
        for key in ("executor", "build", "observed", "file", "sha256"):
            if not isinstance(row.get(key), str) or not row[key].strip():
                raise ValueError("MISSING_EVIDENCE_FIELD:" + key)
        target = (root / row["file"]).resolve()
        if not target.is_relative_to(root) or not target.is_file():
            raise ValueError("INVALID_EVIDENCE_PATH")
        if not re.fullmatch(r"[a-f0-9]{64}", row["sha256"]) or digest_bytes(target.read_bytes()) != row["sha256"]:
            raise ValueError("EVIDENCE_HASH_MISMATCH")
        if row.get("status") not in {"PASSOU", "FALHOU"}:
            raise ValueError("INVALID_FUNCTIONAL_RESULT")
    return {"total": len(rows), "passed": sum(r["status"] == "PASSOU" for r in rows),
            "status": "EVIDENCE_CHECKED_NOT_CERTIFIED"}

def propose_functional_criteria(ledger, plan, expected, rows, folder, scope):
    """Produce criterion-level proposals from validated cases; no canonical mutation.

    Scope is an explicit case-to-criterion contract, not inferred from CI success.
    """
    validate_functional_evidence_batch(expected, rows, folder)
    if set(scope) != set(expected):
        raise ValueError("FUNCTIONAL_SCOPE_COVERAGE_MISMATCH")
    population = {r["id"]: r for r in candidate_closure_criteria(ledger, plan)}
    grouped = {}
    for row in rows:
        binding = scope[row["id"]]
        eid, criterion = binding["execution"], binding["criterion"]
        if eid not in population or criterion not in {
                c["id"] for c in population[eid]["criteria"]}:
            raise ValueError("UNKNOWN_FUNCTIONAL_SCOPE")
        grouped.setdefault((eid, criterion), []).append(row)
    proposals = []
    for (eid, criterion), cases in sorted(grouped.items()):
        if criterion not in population[eid]["open"]:
            continue
        if all(c["status"] == "PASSOU" for c in cases):
            proposals.append({"execution": eid, "criterion": criterion,
                              "proposed_status": "APROVADO",
                              "evidence": [{"case": c["id"], "build": c["build"],
                                            "file": c["file"], "sha256": c["sha256"]}
                                           for c in cases],
                              "disposition": "HOLD_SCOPE_AUTHENTICATION_AND_PUBLICATION",
                              "formal_closure": False})
    return proposals

def validate_candidate_review_structure(row, executors):
    """Structural review check only; does not authenticate reviewer identity."""
    for key in ("reviewer", "decision", "evidence"):
        if not isinstance(row.get(key), str) or not row[key].strip():
            raise ValueError("INCOMPLETE_REVIEW:" + key)
    if row["reviewer"].strip().casefold() in {x.strip().casefold() for x in executors}:
        raise ValueError("REVIEWER_NOT_INDEPENDENT")
    if row["decision"] not in {"APPROVED", "REJECTED", "HOLD"}:
        raise ValueError("INVALID_REVIEW_DECISION")
    return "STRUCTURE_CHECKED_NOT_AUTHENTICATED"

def candidate_restore_snapshot(root, commit):
    """Adapt offline restore candidate; never modifies canonical files."""
    import re, tarfile, tempfile, time
    from pathlib import Path
    if not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise ValueError("FULL_COMMIT_REQUIRED")
    start = time.monotonic()
    with tempfile.TemporaryDirectory(prefix="efx-restore-") as d:
        archive = Path(d) / "snapshot.tar"
        restored = Path(d) / "restored"
        subprocess.run(["git", "-C", str(root), "archive", "--format=tar", "-o", str(archive), commit], check=True, timeout=120)
        with tarfile.open(archive) as t:
            t.extractall(restored, filter="data")
        return {"commit": commit, "archive_sha256": digest_bytes(archive.read_bytes()),
                "files": sum(x.is_file() for x in restored.rglob("*")),
                "elapsed_seconds": round(time.monotonic()-start, 3),
                "rpo": "NOT_MEASURED", "status": "RESTORE_CANDIDATE_NOT_APPROVED"}

def run_checks():
    ledger = json.loads(LEDGER.read_text(encoding="utf-8"))
    from tools.efx.counter import resolve_plan
    reference = json.loads((ROOT / REGISTER_POINTERS[0][0]).read_bytes())["active_execution_plan"]
    plan = resolve_plan(ledger, reference)
    if plan is None:
        raise ValueError("ACTIVE_PLAN_MISSING")
    states = {e["id"]: e["status"] for e in plan["items"]}
    identity = active_ledger_identity(ROOT, ledger)
    mismatches = {key: {"declared": reference.get(key), "observed": value}
                  for key, value in identity.items() if reference.get(key) != value}
    results = [{"execution": "EXEC-000090", "returncode": 0,
                "diagnostic_only": True, "ledger_identity": identity,
                "reference_mismatches": mismatches,
                "disposition": "HOLD_IDENTITY_RECONCILIATION" if mismatches else "IDENTITY_MATCH",
                "formal_closure": False}]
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
        inventory["all_branches"] = branch_inventory(ledger, plan)
        results.append({"execution":"EXEC-000069","returncode":0,"diagnostics":inventory})
        results.append({"execution":"EXEC-000070","returncode":0,"diagnostics_ref":"EXEC-000069"})
        results.append({"execution":"EXEC-000090","returncode":0,"diagnostics_ref":"EXEC-000069","implementation":"PINNED_CURRENT_POSITION"})
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        results.append({"execution":"EXEC-000069","returncode":1,"stderr":str(exc)})
    try:
        results.append({"execution":"EXEC-000094","returncode":0,"functional_inventory":functional_case_inventory(),"compatibility":candidate_compatibility(),"projections":candidate_projections(),"activity_templates":candidate_activity_templates()})
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as exc:
        results.append({"execution":"EXEC-000094","returncode":1,"stderr":str(exc)})
    try:
        snapshot = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
        results.append({"execution": "EXEC-000089", "returncode": 0,
                        "diagnostic_only": True, "restore": candidate_restore_snapshot(ROOT, snapshot)})
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        results.append({"execution": "EXEC-000089", "returncode": 1, "stderr": str(exc)})
    # Read-only artifact identity diagnostics; no semantic disposition or closure.
    try:
        from collections import Counter
        work = json.loads((ROOT / "registers/work-status/r.w.artifact-work-status.register.json").read_text(encoding="utf-8"))
        artifacts = work["artifacts"]
        if not isinstance(artifacts, list):
            raise ValueError("UNSUPPORTED_ARTIFACT_REGISTER_SHAPE")
        raw = subprocess.check_output(["git", "ls-tree", "-r", "-z", "HEAD"], cwd=ROOT)
        tracked = {}
        for entry in raw.split(bytes([0])):
            if entry:
                meta, path = entry.split(bytes([9]), 1)
                mode, kind, oid = meta.decode("ascii").split()
                if kind == "blob":
                    tracked[path.decode("utf-8", "surrogateescape")] = oid
        counts = Counter(row["path"] for row in artifacts)
        missing = sorted(set(tracked) - set(counts))
        absent = sorted(set(counts) - set(tracked))
        duplicates = sorted(path for path, count in counts.items() if count > 1)
        changed = sorted(row["path"] for row in artifacts if row["path"] in tracked and row.get("blob_sha") != tracked[row["path"]])
        results.append({"execution":"EXEC-000071","returncode":0,"diagnostic_only":True,
                        "unregistered_candidates":missing,"scope_equivalence_verified":False})
        results.append({"execution":"EXEC-000072","returncode":0,"diagnostic_only":True,
                        "absent_candidates":absent,"obsolescence_verified":False})
        results.append({"execution":"EXEC-000092","returncode":int(bool(duplicates)),"diagnostic_only":True,
                        "duplicate_paths":duplicates,"changed_identity_candidates":changed,
                        "alias_equivalence_verified":False})
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as exc:
        for eid in ("EXEC-000071","EXEC-000072","EXEC-000092"):
            results.append({"execution":eid,"returncode":1,"stderr":str(exc)})
    # Reuse canonical fingerprint implementation for a pinned tracked-file census.
    try:
        from validators.dependency_fingerprints import digest_bytes as canonical_digest
        raw = subprocess.check_output(["git", "ls-tree", "-r", "-z", "HEAD"], cwd=ROOT)
        catalogue = []
        for entry in raw.split(bytes([0])):
            if not entry:
                continue
            meta, path = entry.split(bytes([9]), 1)
            mode, kind, oid = meta.decode("ascii").split()
            if kind != "blob" or mode not in ("100644", "100755") or not path.endswith(b".py"):
                continue
            content = subprocess.check_output(["git", "cat-file", "blob", oid], cwd=ROOT)
            catalogue.append({"path":path.decode("utf-8","surrogateescape"),"git_oid":oid,
                              "sha256":canonical_digest(content),"bytes":len(content)})
        results.append({"execution":"EXEC-000088","returncode":int(not catalogue),
                        "diagnostic_only":True,"catalogue":catalogue,
                        "source_commit":subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip(),
                        "external_provenance_verified":False})
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        results.append({"execution":"EXEC-000088","returncode":1,"stderr":str(exc)})
    # Reuse existing architectural inventory and kernel contract, without granting approval.
    try:
        from tools.program.program_run import kernel_integration_inventory
        from tools.program.ci_impact import kernel_contract
        inventory = kernel_integration_inventory(ROOT)
        contract = kernel_contract(ROOT)
        results.append({"execution":"EXEC-000067","returncode":0,"diagnostic_only":True,
                        "inventory":inventory,"integration_verified":False})
        results.append({"execution":"EXEC-000096","returncode":0,"diagnostic_only":True,
                        "contract":contract,"executor_auditor_separation_verified":False})
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as exc:
        for eid in ("EXEC-000067","EXEC-000096"):
            results.append({"execution":eid,"returncode":1,"stderr":str(exc)})
    # Reuse canonical reconciliation and architectural discovery for candidate coverage.
    try:
        from tools.program.program_run import automation_inventory, aut03_inventory
        controls = automation_inventory(ROOT)
        architecture = aut03_inventory(ROOT, controls)
        results.append({"execution":"EXEC-000093","returncode":0,"diagnostic_only":True,
                        "architecture":architecture,"referential_contract_coverage_verified":False})
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as exc:
        results.append({"execution":"EXEC-000093","returncode":1,"stderr":str(exc)})
    # Reuse canonical plan reconciliation for activity-to-deliverable coverage.
    try:
        from tools.program.program_run import automation_traceability
        trace = automation_traceability(ROOT, ledger)
        results.append({"execution":"EXEC-000074","returncode":0,"diagnostic_only":True,
                        "traceability":trace,"deliverable_completion_verified":False})
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as exc:
        results.append({"execution":"EXEC-000074","returncode":1,"stderr":str(exc)})
    # Shared evidence audit for both homologation scopes; never authenticate an opinion here.
    try:
        from tools.program.program_run import evidence_fingerprint_audit
        evidence_audit = evidence_fingerprint_audit(ROOT)
        for eid in ("EXEC-000068", "EXEC-000077"):
            results.append({"execution":eid,"returncode":0,"diagnostic_only":True,
                            "evidence_counts":evidence_audit["counts"],
                            "register_version":evidence_audit["register_version"],
                            "homologation_verified":False,"independent_review_verified":False})
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as exc:
        for eid in ("EXEC-000068", "EXEC-000077"):
            results.append({"execution":eid,"returncode":1,"stderr":str(exc)})
    # Inventory licence evidence from the existing governance control.
    try:
        from tools.program.program_run import m05_identity
        master = json.loads((ROOT / "planning/p.m.master-plan.plan.json").read_text())
        identity = m05_identity(master)
        results.append({"execution":"EXEC-000085","returncode":0,"diagnostic_only":True,
                        "identity":identity,"source_licences_verified":False,
                        "ingestion_authorized":False})
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as exc:
        results.append({"execution":"EXEC-000085","returncode":1,"stderr":str(exc)})
    dependency = dependency_diagnostics(ledger, plan)
    results.append({"execution":"EXEC-000095","returncode":int(bool(dependency["cycles"] or dependency["unresolved"])),"diagnostics":dependency})
    reconciliation = reconciliation_diagnostics(ledger, plan)
    results.append({"execution":"EXEC-000091","returncode":int(bool(reconciliation["duplicate_execution_ids"] or reconciliation["unknown_execution_refs"] or reconciliation["unmapped_findings"])),"diagnostics":reconciliation})
    reconciliation["candidate_patch"] = candidate_remaining_patch(plan, reconciliation)
    from tools.efx.counter import reconcile as reconcile_history
    from tools.efx.executors import Repo
    try:
        historical_counter = reconcile_history(Repo(ROOT))
        reconciliation["historical_counter"] = historical_counter
        if historical_counter["status"].startswith("HOLD"):
            reconciliation["candidate_patch"] = {"status": historical_counter["status"], "operations": []}
    except (ValueError, KeyError, TypeError, OSError, subprocess.CalledProcessError) as exc:
        reconciliation["candidate_patch"] = {"status": "HOLD_HISTORY_INVALID", "operations": []}
        reconciliation["historical_counter_error"] = str(exc)
    try:
        if reconciliation["candidate_patch"]["status"].startswith("HOLD"):
            raise ValueError(reconciliation["candidate_patch"]["status"])
        reconciliation["register_candidates"] = register_candidates(ROOT, ledger, plan, reconciliation)
        reconciliation["candidate_validation"] = validate_candidate_batch(ROOT, reconciliation["register_candidates"])
        reconciliation["materialized_candidates"] = materialize_candidate_batch(ROOT, reconciliation["register_candidates"])
        reconciliation["staging_evidence"] = stage_candidate_batch(ROOT, reconciliation["materialized_candidates"])
    except (OSError, ValueError, KeyError, TypeError) as exc:
        results.append({"execution":"EXEC-000073","returncode":1,"stderr":str(exc)})
    from collections import Counter
    open_ids = {k for k,v in states.items() if v in {"PARCIAL","PLANEJADO","PENDENTE","EM_EXECUCAO"}}
    mapped = Counter(ref for row in plan.get("qualification_mapping", []) for ref in row["execution_refs"])
    gaps = sorted(open_ids - mapped.keys())
    duplicates = sorted(k for k,v in mapped.items() if v > 1)
    unknown = sorted(mapped.keys() - states.keys())
    results.append({"execution":"EXEC-000076","returncode":int(bool(gaps or duplicates or unknown)),
                    "diagnostics":{"open_count":len(open_ids),"mapped_open":len(open_ids & mapped.keys()),
                                   "unmapped":gaps,"duplicate_mappings":duplicates,"unknown":unknown}})
    # Explicitly distinguish successful reconciliation diagnostics from closure.
    if not any(r["execution"] == "EXEC-000073" for r in results):
        results.append({"execution": "EXEC-000073",
                        "returncode": int(bool(reconciliation["duplicate_execution_ids"] or
                                               reconciliation["unknown_execution_refs"] or
                                               reconciliation["unmapped_findings"])),
                        "diagnostics": {"remaining_delta": reconciliation["remaining_delta"],
                                        "candidate_patch": reconciliation["candidate_patch"],
                                        "disposition": "REVIEW_REQUIRED" if reconciliation["remaining_delta"] else "NO_COUNTER_CHANGE"}})
    try:
        history = historical_candidate_evidence(ledger)
        for eid, subset in (("EXEC-000048", history[:15]), ("EXEC-000049", history[15:])):
            results.append({"execution": eid, "returncode": 0, "diagnostic_only": True, "historical_evidence": subset})
    except (ValueError, KeyError, OSError) as exc:
        results.append({"execution": "EXEC-000049", "returncode": 1, "stderr": str(exc)})
    closure_criteria = candidate_closure_criteria(ledger, plan)
    # Publication readiness is distinct from successful candidate preparation.
    authorization = plan.get("automation_authorization", {})
    candidate = reconciliation.get("materialized_candidates", {})
    staging = reconciliation.get("staging_evidence", {})
    prepared = ("files" in candidate and staging.get("replay_operation_count") == 0
                and not any(r["returncode"] for r in results))
    publication = {"candidate_prepared": prepared,
                   "write_enabled": authorization.get("write_enabled") is True,
                   "authenticated_audit": "NOT_VERIFIED",
                   "disposition": "HOLD_AUTHENTICATED_AUDIT_REQUIRED",
                   "canonical_mutation": False}
    for eid in ("EXEC-000081", "EXEC-000097"):
        results.append({"execution": eid, "returncode": 0,
                        "diagnostic_only": True, "publication_readiness": publication})
    # Reconcile existing validator evidence rather than rerunning the same controls.
    for eid, sources in (
        ("EXEC-000047", ("EXEC-000063", "EXEC-000066")),
        ("EXEC-000087", ("EXEC-000063", "EXEC-000065")),
    ):
        checks = [r for r in results if r["execution"] in sources]
        observed = {r["execution"] for r in checks}
        results.append({"execution":eid,"returncode":int(observed != set(sources) or any(r["returncode"] for r in checks)),
                        "diagnostic_only":True,"reused_checks":list(sources),
                        "observed_checks":sorted(observed),"normative_semantics_verified":False,
                        "formal_closure":False})
    # Remaining diagnostic probes: exercise existing guards, never manufacture approval.
    import hashlib
    def probe(eid, fn):
        try:
            evidence = fn()
            results.append({"execution":eid,"returncode":0,"diagnostic_only":True,
                            "evidence":evidence,"formal_closure":False})
        except Exception as exc:
            results.append({"execution":eid,"returncode":1,"stderr":str(exc)})
    def reject(fn, expected):
        try:
            fn()
        except ValueError as exc:
            if expected in str(exc):
                return expected
            raise
        raise ValueError("NEGATIVE_TEST_ACCEPTED:" + expected)
    def functional_probe():
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / "synthetic.txt"
            target.write_bytes(b"synthetic validator fixture")
            row = {"id":"fixture","executor":"fixture","build":"fixture","observed":"fixture",
                   "file":target.name,"sha256":digest_bytes(target.read_bytes()),"status":"PASSOU"}
            positive = validate_functional_evidence_batch(["fixture"], [row], folder)
            negative = reject(lambda: validate_functional_evidence_batch(["fixture"], [{**row,"sha256":"0"*64}], folder), "EVIDENCE_HASH_MISMATCH")
            return {"synthetic_positive":positive,"synthetic_negative":negative,"native_excel_verified":False}
    probe("EXEC-000064", functional_probe)
    def review_probe():
        row = {"reviewer":"fixture-reviewer","decision":"HOLD","evidence":"synthetic"}
        return {"structural":validate_candidate_review_structure(row, ["fixture-executor"]),
                "self_review_rejected":reject(lambda: validate_candidate_review_structure(row, ["FIXTURE-REVIEWER"]), "REVIEWER_NOT_INDEPENDENT"),
                "invalid_decision_rejected":reject(lambda: validate_candidate_review_structure({**row,"decision":"INVALID"}, []), "INVALID_REVIEW_DECISION"),
                "authentication_verified":False,"actual_independence_verified":False}
    review = {}
    def shared_review():
        if not review:
            review.update(review_probe())
        return review
    for eid in ("EXEC-000078","EXEC-000079","EXEC-000080"):
        probe(eid, shared_review)
    def publication_probe():
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            path = REGISTER_POINTERS[0][0]
            target = root / path
            target.parent.mkdir(parents=True)
            target.write_bytes(b"synthetic publication fixture")
            batch = {"files":[{"path":path,"output_sha256":digest_bytes(target.read_bytes())}]}
            positive = verify_published_batch(root, batch)
            target.write_bytes(b"tampered fixture")
            negative = reject(lambda: verify_published_batch(root, batch), "POST_PUBLICATION_HASH_MISMATCH")
            scope = reject(lambda: verify_published_batch(root, {"files":[{"path":"outside.json","output_sha256":"0"*64}]}), "INVALID_PUBLICATION_SCOPE")
            return {"synthetic_positive":positive,"tampering_rejected":negative,"scope_rejected":scope,"remote_publication_verified":False}
    probe("EXEC-000082", publication_probe)
    probe("EXEC-000083", lambda: {"review":shared_review(),"publication":publication_probe(),"security_suite_complete":False})
    def normative_probe():
        raw = subprocess.check_output(["git","ls-files","-z"], cwd=ROOT)
        paths = sorted(p.decode("utf-8","surrogateescape") for p in raw.split(bytes([0])) if p)
        candidates = [p for p in paths if any(t in p.casefold() for t in ("normativ","normative","reg-30","metamodel","metamodelo"))]
        return {"candidate_paths":candidates,"candidate_count":len(candidates),
                "qualification_mapping":plan.get("qualification_mapping",[]),
                "official_sources_verified":False,"proposal_reconciliation_verified":False,
                "applicability_verified":False,"validity_verified":False}
    normative = {}
    def shared_normative():
        if not normative:
            normative.update(normative_probe())
        return normative
    for eid in ("EXEC-000084","EXEC-000086"):
        probe(eid, shared_normative)
    # The completion gate appended below is itself the EXEC-000075 diagnostic.
    covered = {r["execution"] for r in results} | {"EXEC-000075"}
    # A passing diagnostic is not evidence of completed automation.
    missing = sorted(open_ids - covered)
    failed = sorted({r["execution"] for r in results if r["returncode"]})
    completion = {"open_count": len(open_ids),
                  "diagnostic_coverage_count": len(open_ids & covered),
                  "missing_handlers": missing,
                  "failed_checks": failed,
                  "unresolved_counter_delta": reconciliation["remaining_delta"],
                  "publication": publication["disposition"],
                  "status": "NOT_COMPLETE",
                  "formal_closure": False, "candidate_closure_criteria": closure_criteria}
    results.append({"execution": "EXEC-000075", "returncode": 0,
                    "diagnostic_only": True, "completion_gate": completion})
    return {"commit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
            "ledger_version": ledger["version"], "mode": "READ_ONLY_DIAGNOSTICS",
            "results": results, "open_without_diagnostic_handler": sorted(
                k for k,v in states.items() if v in {"PARCIAL","PLANEJADO","PENDENTE","EM_EXECUCAO"} and k not in covered),
            "formal_approval": "NOT_INFERRED", "publication": "DISABLED", "completion_gate": completion}

def main():
    report = run_checks()
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return int(any(r["returncode"] != 0 for r in report["results"]))

if __name__ == "__main__":
    raise SystemExit(main())
