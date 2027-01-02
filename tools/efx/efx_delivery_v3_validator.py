#!/usr/bin/env python3
"""Candidate EFX Delivery Standard v3 validator (read-only, fail-closed).

This tool checks document completeness and evidence-backed traceability. It does
NOT certify semantic truth, approve an EXEC, write canonical registers, or
publish artifacts. A successful result is only PASS_CANDIDATE and still requires
independent human review and any applicable EFX authorization.

Expected dossier extension: ``candidate_delivery_v3`` with sections, criteria,
activities, artifacts, requirements, tests, evidence, claims, dependencies,
ci, and certification. Invoked only through the existing EFX validation path.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
from pathlib import Path
from typing import Any

CONTRACT_PATH = "governance/g.efx-delivery-standard-v3.contract.json"
SCHEMA_PATH = "governance/g.efx-delivery-standard-v3.schema.json"
REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
_CONTRACT = json.loads((REPOSITORY_ROOT / CONTRACT_PATH).read_text(encoding="utf-8"))
SECTION_IDS = [row["id"] for row in _CONTRACT["sections"]]
SECTION_TITLES = {row["id"]: row["title"] for row in _CONTRACT["sections"]}
CRITERION_IDS = list(_CONTRACT["canonical_criterion_ids"])
PILOT_EXEC_IDS = set(_CONTRACT["pilot_execs"])
PLACEHOLDER_RE = re.compile(
    r"\b(TODO|TBD|A_DECIDIR|PREENCHER|PLACEHOLDER|DESCREVER AQUI|N[IÃ]O DEFINIDO)\b",
    re.IGNORECASE,
)


def _issue(collection: list[dict[str, str]], code: str, detail: str) -> None:
    collection.append({"code": code, "detail": detail})


def _schema_errors(value: Any, schema: dict[str, Any], path: str = "$", errors=None):
    """Validate the deliberately small JSON-Schema keyword subset used by the contract."""
    if errors is None:
        errors = []
    expected = schema.get("type")
    types = expected if isinstance(expected, list) else [expected] if expected else []
    type_checks = {
        "object": lambda x: isinstance(x, dict),
        "array": lambda x: isinstance(x, list),
        "string": lambda x: isinstance(x, str),
        "boolean": lambda x: isinstance(x, bool),
        "integer": lambda x: isinstance(x, int) and not isinstance(x, bool),
        "number": lambda x: isinstance(x, (int, float)) and not isinstance(x, bool),
        "null": lambda x: x is None,
    }
    if types and not any(type_checks[t](value) for t in types if t in type_checks):
        errors.append({"code": "SCHEMA_TYPE_MISMATCH", "detail": path})
        return errors
    if "const" in schema and value != schema["const"]:
        errors.append({"code": "SCHEMA_CONST_MISMATCH", "detail": path})
    if "enum" in schema and value not in schema["enum"]:
        errors.append({"code": "SCHEMA_ENUM_MISMATCH", "detail": path})
    if isinstance(value, str):
        if len(value) < schema.get("minLength", 0):
            errors.append({"code": "SCHEMA_MIN_LENGTH", "detail": path})
        if "pattern" in schema and not re.search(schema["pattern"], value):
            errors.append({"code": "SCHEMA_PATTERN_MISMATCH", "detail": path})
    if isinstance(value, list):
        if len(value) < schema.get("minItems", 0) or len(value) > schema.get("maxItems", float("inf")):
            errors.append({"code": "SCHEMA_ARRAY_LENGTH", "detail": path})
        if schema.get("uniqueItems"):
            encoded = [json.dumps(item, sort_keys=True, ensure_ascii=False) for item in value]
            if len(encoded) != len(set(encoded)):
                errors.append({"code": "SCHEMA_DUPLICATE_ITEMS", "detail": path})
        item_schema = schema.get("items")
        if isinstance(item_schema, dict):
            for index, item in enumerate(value):
                _schema_errors(item, item_schema, f"{path}[{index}]", errors)
    if isinstance(value, dict):
        missing = sorted(set(schema.get("required", [])) - set(value))
        if missing:
            errors.append({"code": "SCHEMA_REQUIRED_MISSING", "detail": f"{path}:{','.join(missing)}"})
        properties = schema.get("properties", {})
        if schema.get("additionalProperties") is False:
            extra = sorted(set(value) - set(properties))
            if extra:
                errors.append({"code": "SCHEMA_ADDITIONAL_PROPERTY", "detail": f"{path}:{','.join(extra)}"})
        for key, child_schema in properties.items():
            if key in value:
                _schema_errors(value[key], child_schema, f"{path}.{key}", errors)
    return errors


def _is_meaningful(text: Any, minimum: int = 24) -> bool:
    if not isinstance(text, str):
        return False
    value = " ".join(text.split())
    return len(value) >= minimum and not PLACEHOLDER_RE.search(value)


def _walk_exec_rows(value: Any, exec_id: str):
    """Yield objects matching an EXEC id, regardless of Ledger nesting."""
    if isinstance(value, dict):
        if value.get("id") == exec_id or value.get("exec") == exec_id:
            yield value
        for child in value.values():
            yield from _walk_exec_rows(child, exec_id)
    elif isinstance(value, list):
        for child in value:
            yield from _walk_exec_rows(child, exec_id)


def canonical_criteria(ledger: dict[str, Any], exec_id: str) -> dict[str, str]:
    """Return canonical criterion descriptions for an EXEC from the Ledger."""
    matches: dict[str, str] = {}
    for row in _walk_exec_rows(ledger, exec_id):
        closure = row.get("formal_closure_check", {})
        criteria = closure.get("criteria", []) if isinstance(closure, dict) else []
        for criterion in criteria if isinstance(criteria, list) else []:
            if isinstance(criterion, dict) and criterion.get("id"):
                matches[str(criterion["id"])] = str(criterion.get("description", ""))
    return matches


def known_exec_ids(ledger: dict[str, Any]) -> set[str]:
    """Collect EXEC identities only from canonical record ``id`` fields."""
    result: set[str] = set()

    def visit(value: Any) -> None:
        if isinstance(value, dict):
            identifier = value.get("id")
            if isinstance(identifier, str) and re.fullmatch(r"EXEC-\d{6}", identifier):
                result.add(identifier)
            for child in value.values():
                visit(child)
        elif isinstance(value, list):
            for child in value:
                visit(child)

    visit(ledger)
    return result


def _changed_files(root: Path, base_sha: str) -> dict[str, dict[str, str | None]]:
    """Read the complete Git diff, including deletion and rename identities."""
    raw = subprocess.check_output(
        ["git", "-C", str(root), "diff", "--name-status", "-z", "--find-renames",
         f"{base_sha}...HEAD"],
        stderr=subprocess.STDOUT,
    )
    fields = raw.decode("utf-8", "surrogateescape").split("\0")
    result: dict[str, dict[str, str | None]] = {}
    i = 0
    while i < len(fields) and fields[i]:
        status = fields[i]
        i += 1
        if status.startswith("R"):
            old_path, new_path = fields[i], fields[i + 1]
            i += 2
            result[old_path] = {"status": "D", "old_path": None}
            result[new_path] = {"status": "R", "old_path": old_path}
        elif status.startswith("C"):
            old_path, new_path = fields[i], fields[i + 1]
            i += 2
            result[new_path] = {"status": "A", "old_path": None}
        else:
            path = fields[i]
            i += 1
            result[path] = {"status": status[0], "old_path": None}
    return result


def _git_blob_sha(root: Path, ref: str, path: str) -> str | None:
    try:
        return subprocess.check_output(
            ["git", "-C", str(root), "rev-parse", f"{ref}:{path}"],
            stderr=subprocess.DEVNULL, text=True,
        ).strip()
    except subprocess.CalledProcessError:
        return None


def _markdown_sections(body: str) -> tuple[dict[str, str], list[str]]:
    """Read D01-D32 Markdown headings and their content blocks."""
    headings: list[tuple[int, str, int]] = []
    for number, line in enumerate(body.splitlines()):
        match = re.match(r"^(#{1,6})\s+(D\d{2})(?:\b|\s|[—-])", line.strip())
        if match:
            headings.append((number, match.group(2), len(match.group(1))))
    blocks: dict[str, str] = {}
    duplicates: list[str] = []
    lines = body.splitlines()
    for index, (line_number, section_id, level) in enumerate(headings):
        end = len(lines)
        for next_line, _, next_level in headings[index + 1:]:
            if next_level <= level:
                end = next_line
                break
        if section_id in blocks:
            duplicates.append(section_id)
        blocks[section_id] = "\n".join(lines[line_number + 1:end]).strip()
    return blocks, duplicates


def validate_document(
    document: dict[str, Any],
    pr_body: str,
    root: Path,
    exec_id: str,
    changed: dict[str, dict[str, str | None]],
    canonical: dict[str, str],
    known_execs: set[str] | None = None,
    ci_lookup=None,
    ownership_by_path: dict[str, dict[str, Any]] | None = None,
    activity_owners: dict[str, str] | None = None,
    dossier_path: str | None = None,
) -> dict[str, Any]:
    """Validate candidate v3 data. ``ci_lookup`` may independently query GitHub Actions."""
    errors: list[dict[str, str]] = []
    holds: list[dict[str, str]] = []

    def ref_set(value: Any, owner: str) -> set[str]:
        if not isinstance(value, list) or any(not isinstance(item, str) for item in value):
            _issue(errors, "REFERENCE_LIST_INVALID", owner)
            return set()
        return set(value)

    delivery = document.get("candidate_delivery_v3")
    if not isinstance(delivery, dict):
        _issue(holds, "V3_CONTRACT_MISSING", "candidate_delivery_v3 não está definido no dossiê.")
    if document.get("exec") != exec_id:
        _issue(errors, "EXEC_ID_MISMATCH", f"Dossiê identifica {document.get('exec')!r}; esperado {exec_id}.")
    if not isinstance(delivery, dict):
        status = "FAIL" if errors else "HOLD"
        return {
            "status": status, "exec": exec_id,
            "standard": "EFX Delivery Standard v3 candidate",
            "errors": errors, "holds": holds,
            "counts": {"sections": 0, "criteria": 0, "activities": 0,
                       "requirements": 0, "artifacts": 0, "tests": 0,
                       "evidence": 0, "claims": 0},
            "semantic_review": "HUMAN_REQUIRED; automated traceability is not proof of semantic truth",
            "formal_closure": False, "certified": False,
            "canonical_writeback": False, "publication_authorized": False,
        }
    try:
        schema = json.loads((REPOSITORY_ROOT / SCHEMA_PATH).read_text(encoding="utf-8"))
        errors.extend(_schema_errors(delivery, schema))
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        _issue(errors, "V3_SCHEMA_UNAVAILABLE", str(exc))
    if delivery.get("version") != "3.0.0":
        _issue(holds, "V3_VERSION_MISSING", "A versão do contrato deve ser 3.0.0.")

    # 1) The 32 sections must be substantive, individually applicable, and present in PR prose.
    section_rows = delivery.get("sections", [])
    section_map: dict[str, dict[str, Any]] = {}
    if not isinstance(section_rows, list):
        section_rows = []
    for row in section_rows:
        if not isinstance(row, dict) or not isinstance(row.get("id"), str):
            _issue(errors, "INVALID_SECTION_ROW", "Cada seção precisa ser um objeto com id.")
            continue
        sid = row["id"]
        if sid in section_map:
            _issue(errors, "DUPLICATE_SECTION", sid)
        section_map[sid] = row
    missing = sorted(set(SECTION_IDS) - set(section_map))
    extra = sorted(set(section_map) - set(SECTION_IDS))
    if missing:
        _issue(holds, "MISSING_SECTIONS", ", ".join(missing))
    if extra:
        _issue(errors, "UNKNOWN_SECTIONS", ", ".join(extra))
    body_sections, duplicate_headings = _markdown_sections(pr_body)
    if duplicate_headings:
        _issue(errors, "DUPLICATE_PR_SECTION_HEADINGS", ", ".join(sorted(set(duplicate_headings))))
    missing_body = sorted(set(SECTION_IDS) - set(body_sections))
    if missing_body:
        _issue(holds, "PR_BODY_SECTIONS_MISSING", ", ".join(missing_body))
    for sid in SECTION_IDS:
        row = section_map.get(sid)
        if row:
            applicability = row.get("applicability")
            content = row.get("content", "")
            if row.get("title") != SECTION_TITLES[sid]:
                _issue(errors, "SECTION_TITLE_DRIFT", sid)
            if applicability == "NOT_APPLICABLE":
                if not _is_meaningful(row.get("na_rationale"), 40):
                    _issue(holds, "N_A_WITHOUT_RATIONALE", sid)
            elif applicability != "APPLICABLE":
                _issue(holds, "SECTION_APPLICABILITY_UNDEFINED", sid)
            if not _is_meaningful(content):
                _issue(holds, "SECTION_CONTENT_INSUFFICIENT", sid)
        body_text = body_sections.get(sid)
        if body_text is not None and not _is_meaningful(body_text, 24):
            _issue(holds, "PR_SECTION_CONTENT_INSUFFICIENT", sid)

    # 2) Canonical CHK population and bidirectional activity/test/evidence traceability.
    criteria = delivery.get("criteria", [])
    if not isinstance(criteria, list):
        criteria = []
    criterion_map: dict[str, dict[str, Any]] = {}
    for row in criteria:
        if not isinstance(row, dict) or not isinstance(row.get("id"), str):
            _issue(errors, "INVALID_CRITERION_ROW", "Cada critério precisa ser um objeto com id.")
            continue
        cid = row["id"]
        if cid in criterion_map:
            _issue(errors, "DUPLICATE_CRITERION", cid)
        criterion_map[cid] = row
    if not canonical:
        _issue(holds, "CANONICAL_CRITERIA_UNAVAILABLE", exec_id)
    expected_criteria = set(canonical) if canonical else set(CRITERION_IDS)
    if expected_criteria != set(CRITERION_IDS):
        _issue(holds, "CANONICAL_LEDGER_POPULATION_UNEXPECTED",
               f"Ledger retornou {len(expected_criteria)} critérios; o padrão esperado contém 13.")
    if set(criterion_map) != expected_criteria:
        _issue(holds, "CRITERIA_POPULATION_MISMATCH",
               f"faltantes={sorted(expected_criteria-set(criterion_map))}; extras={sorted(set(criterion_map)-expected_criteria)}")
    for cid, row in criterion_map.items():
        canon_text = canonical.get(cid)
        if canon_text and row.get("canonical_description") != canon_text:
            _issue(errors, "CANONICAL_CRITERION_DRIFT", cid)
        if not _is_meaningful(row.get("acceptance"), 16):
            _issue(holds, "CRITERION_ACCEPTANCE_MISSING", cid)
        if not row.get("activity_refs"):
            _issue(holds, "CRITERION_ACTIVITY_UNLINKED", cid)
        if not row.get("test_refs"):
            _issue(holds, "CRITERION_TEST_UNLINKED", cid)
        if not row.get("evidence_refs"):
            _issue(holds, "CRITERION_EVIDENCE_UNLINKED", cid)

    activities = delivery.get("activities", [])
    activity_ids: set[str] = set()
    if not isinstance(activities, list):
        activities = []
    for row in activities:
        if not isinstance(row, dict) or not row.get("id"):
            _issue(errors, "INVALID_ACTIVITY_ROW", "Atividade sem id.")
            continue
        aid = str(row["id"])
        if aid in activity_ids:
            _issue(errors, "DUPLICATE_ACTIVITY", aid)
        activity_ids.add(aid)
        for field in ("owner_exec", "requirement_refs", "criterion_refs", "artifact_refs", "test_refs"):
            value = row.get(field)
            if not value:
                _issue(holds, "ACTIVITY_FIELD_MISSING", f"{aid}:{field}")
        activity_owner = row.get("owner_exec")
        if known_execs is not None and activity_owner not in known_execs and activity_owner != exec_id:
            _issue(holds, "ACTIVITY_OWNER_NOT_IN_LEDGER", f"{aid}:{activity_owner}")
        if activity_owners is not None and activity_owners.get(aid) != activity_owner:
            _issue(errors, "ACTIVITY_OWNER_MISMATCH", f"{aid}:{activity_owner}")
        unknown = ref_set(row.get("criterion_refs", []), f"{aid}:criterion_refs") - set(criterion_map)
        if unknown:
            _issue(errors, "ACTIVITY_UNKNOWN_CRITERIA", f"{aid}:{sorted(unknown)}")

    for cid, row in criterion_map.items():
        activity_refs = ref_set(row.get("activity_refs", []), f"{cid}:activity_refs")
        if activity_refs - activity_ids:
            _issue(errors, "CRITERION_UNKNOWN_ACTIVITIES", cid)
        for aid in activity_refs & activity_ids:
            activity = next((item for item in activities
                             if isinstance(item, dict) and str(item.get("id")) == aid), {})
            if cid not in ref_set(activity.get("criterion_refs", []), f"{aid}:criterion_refs"):
                _issue(errors, "CRITERION_ACTIVITY_LINK_NOT_BIDIRECTIONAL", f"{cid}:{aid}")
    for activity in activities:
        if not isinstance(activity, dict):
            continue
        aid = str(activity.get("id", ""))
        for cid in ref_set(activity.get("criterion_refs", []), f"{aid}:criterion_refs") & set(criterion_map):
            if aid not in ref_set(criterion_map[cid].get("activity_refs", []), f"{cid}:activity_refs"):
                _issue(errors, "ACTIVITY_CRITERION_LINK_NOT_BIDIRECTIONAL", f"{aid}:{cid}")

    requirements = delivery.get("requirements", [])
    requirement_ids: set[str] = set()
    if not isinstance(requirements, list):
        requirements = []
    for row in requirements:
        if not isinstance(row, dict) or not row.get("id"):
            _issue(errors, "INVALID_REQUIREMENT_ROW", "Requisito sem id.")
            continue
        rid = str(row["id"])
        if rid in requirement_ids:
            _issue(errors, "DUPLICATE_REQUIREMENT", rid)
        requirement_ids.add(rid)
        if not _is_meaningful(row.get("source"), 8):
            _issue(holds, "REQUIREMENT_SOURCE_MISSING", rid)
        if row.get("applicability") not in {"APPLICABLE", "NOT_APPLICABLE"}:
            _issue(holds, "REQUIREMENT_APPLICABILITY_UNDEFINED", rid)
        if row.get("applicability") == "NOT_APPLICABLE" and not _is_meaningful(row.get("rationale"), 40):
            _issue(holds, "REQUIREMENT_N_A_WITHOUT_RATIONALE", rid)
        if not row.get("criterion_refs"):
            _issue(holds, "REQUIREMENT_CRITERIA_UNLINKED", rid)
        elif ref_set(row["criterion_refs"], f"{rid}:criterion_refs") - set(criterion_map):
            _issue(errors, "REQUIREMENT_UNKNOWN_CRITERIA", rid)
        if row.get("applicability") == "APPLICABLE" and not row.get("evidence_refs"):
            _issue(holds, "REQUIREMENT_EVIDENCE_UNLINKED", rid)

    for activity in activities:
        if not isinstance(activity, dict):
            continue
        aid = str(activity.get("id", ""))
        unknown_requirements = ref_set(activity.get("requirement_refs", []), f"{aid}:requirement_refs") - requirement_ids
        if unknown_requirements:
            _issue(errors, "ACTIVITY_UNKNOWN_REQUIREMENTS", f"{aid}:{sorted(unknown_requirements)}")

    # 3) Evidence registry and claims. File hashes are recomputed; CI is cross-checked when possible.
    evidence_rows = delivery.get("evidence", [])
    evidence_map: dict[str, dict[str, Any]] = {}
    if not isinstance(evidence_rows, list):
        evidence_rows = []
    for row in evidence_rows:
        if not isinstance(row, dict) or not row.get("id"):
            _issue(errors, "INVALID_EVIDENCE_ROW", "Evidência sem id.")
            continue
        eid = str(row["id"])
        if eid in evidence_map:
            _issue(errors, "DUPLICATE_EVIDENCE_ID", eid)
        evidence_map[eid] = row
        kind = row.get("kind")
        if kind == "repo_file":
            relpath = row.get("path", "")
            target = (root / relpath).resolve()
            try:
                target.relative_to(root.resolve())
            except ValueError:
                _issue(errors, "EVIDENCE_PATH_ESCAPE", eid)
                continue
            if not target.is_file():
                _issue(holds, "EVIDENCE_FILE_MISSING", f"{eid}:{relpath}")
            else:
                actual = hashlib.sha256(target.read_bytes()).hexdigest()
                declared_sha = row.get("sha256")
                if not isinstance(declared_sha, str) or declared_sha.lower() != actual:
                    _issue(errors, "EVIDENCE_SHA256_MISMATCH", eid)
        elif kind == "github_actions":
            run_id = str(row.get("run_id", ""))
            expected_sha = row.get("commit_sha")
            expected_job = row.get("job")
            if not run_id or not expected_sha or not expected_job:
                _issue(holds, "CI_EVIDENCE_INCOMPLETE", eid)
            elif ci_lookup:
                observed = ci_lookup(run_id)
                if not observed:
                    _issue(holds, "CI_RUN_UNVERIFIABLE", eid)
                else:
                    if observed.get("headSha") != expected_sha:
                        _issue(errors, "CI_SHA_MISMATCH", eid)
                    jobs = {job.get("name"): job.get("conclusion") for job in observed.get("jobs", [])}
                    if jobs.get(expected_job) != row.get("conclusion", "success"):
                        _issue(errors, "CI_JOB_RESULT_MISMATCH", eid)
            else:
                _issue(holds, "CI_REQUIRES_INDEPENDENT_LOOKUP", eid)
        else:
            _issue(holds, "EVIDENCE_KIND_UNSUPPORTED", f"{eid}:{kind}")

    def check_refs(refs: Any, owner: str) -> None:
        if not isinstance(refs, list):
            _issue(errors, "EVIDENCE_REFS_NOT_LIST", owner)
            return
        for ref in refs:
            if ref not in evidence_map:
                _issue(errors, "UNKNOWN_EVIDENCE_REFERENCE", f"{owner}:{ref}")

    for row in criterion_map.values():
        check_refs(row.get("evidence_refs", []), str(row.get("id")))
    for row in requirements:
        if isinstance(row, dict):
            check_refs(row.get("evidence_refs", []), str(row.get("id")))
    claims = delivery.get("claims", [])
    if not isinstance(claims, list):
        claims = []
    for row in claims:
        if not isinstance(row, dict) or not row.get("id"):
            _issue(errors, "INVALID_CLAIM_ROW", "Alegação sem id.")
            continue
        claim_id = str(row["id"])
        if not _is_meaningful(row.get("statement"), 20):
            _issue(holds, "CLAIM_CONTENT_INSUFFICIENT", claim_id)
        refs = row.get("evidence_refs", [])
        if not refs:
            _issue(holds, "CLAIM_WITHOUT_EVIDENCE", claim_id)
        check_refs(refs, claim_id)

    # 4) The machine inventory must equal the complete PR diff, including deletions/renames.
    artifact_rows = delivery.get("artifacts", [])
    if not isinstance(artifact_rows, list):
        artifact_rows = []
    artifact_map: dict[str, dict[str, Any]] = {}
    for row in artifact_rows:
        if not isinstance(row, dict) or not row.get("path"):
            _issue(errors, "INVALID_ARTIFACT_ROW", "Artefato sem path.")
            continue
        path = str(row["path"])
        if path in artifact_map:
            _issue(errors, "DUPLICATE_ARTIFACT", path)
        artifact_map[path] = row
        if Path(path).is_absolute() or ".." in Path(path).parts:
            _issue(errors, "ARTIFACT_PATH_ESCAPE", path)
        if not row.get("primary_exec") or not row.get("activity_ref"):
            _issue(holds, "ARTIFACT_OWNERSHIP_INCOMPLETE", path)
        if (not isinstance(row.get("activity_ref"), str) or
                (row.get("activity_ref") not in activity_ids and row.get("activity_ref") != row.get("primary_exec"))):
            _issue(errors, "ARTIFACT_ACTIVITY_UNKNOWN", path)
        if not isinstance(row.get("action"), str) or row.get("action") not in {"CREATE", "UPDATE", "DELETE", "RENAME"}:
            _issue(errors, "ARTIFACT_ACTION_INVALID", path)
        change = changed.get(path)
        if not change:
            _issue(errors, "ARTIFACT_NOT_IN_GIT_DIFF", path)
            continue
        expected_action = {"A": "CREATE", "M": "UPDATE", "D": "DELETE", "R": "RENAME"}.get(change["status"])
        if row.get("action") != expected_action:
            _issue(errors, "ARTIFACT_ACTION_DIFF_MISMATCH", path)
        if change.get("old_path") and row.get("previous_path") != change["old_path"]:
            _issue(errors, "RENAME_SOURCE_MISMATCH", path)
        if change.get("old_path") and row.get("action") != "RENAME":
            _issue(errors, "RENAME_ACTION_REQUIRED", path)
        if change["status"] in {"A", "M", "R"}:
            target = (root / path).resolve()
            try:
                target.relative_to(root.resolve())
            except ValueError:
                _issue(errors, "ARTIFACT_PATH_ESCAPE", path)
                continue
            if not target.is_file():
                _issue(errors, "CHANGED_ARTIFACT_MISSING", path)
            elif path == dossier_path:
                if row.get("sha256") is not None:
                    _issue(errors, "SELF_REFERENTIAL_DOSSIER", path)
            else:
                actual = hashlib.sha256(target.read_bytes()).hexdigest()
                declared_sha = row.get("sha256")
                if not isinstance(declared_sha, str) or declared_sha.lower() != actual:
                    _issue(errors, "ARTIFACT_SHA256_MISMATCH", path)
        if not row.get("criterion_refs"):
            _issue(holds, "ARTIFACT_CRITERIA_UNLINKED", path)
        elif ref_set(row["criterion_refs"], f"{path}:criterion_refs") - set(criterion_map):
            _issue(errors, "ARTIFACT_UNKNOWN_CRITERIA", path)
        owner = row.get("primary_exec")
        if not isinstance(owner, str) or (owner not in (known_execs or set()) and owner != exec_id):
            _issue(holds, "ARTIFACT_OWNER_NOT_IN_LEDGER", path)
        declared = ownership_by_path.get(path) if ownership_by_path is not None else None
        if ownership_by_path is not None:
            if not declared:
                _issue(holds, "ARTIFACT_OWNER_NOT_DECLARED", path)
            elif (row.get("primary_exec") != declared.get("owner") or
                  row.get("activity_ref") != declared.get("activity_ref") or
                  set(row.get("consumer_execs", [])) != set(declared.get("consumer_execs", []))):
                _issue(errors, "ARTIFACT_OWNER_MISMATCH", path)
        for consumer in ref_set(row.get("consumer_execs", []), f"{path}:consumer_execs"):
            if consumer not in (known_execs or set()):
                _issue(errors, "ARTIFACT_CONSUMER_NOT_IN_LEDGER", f"{path}:{consumer}")
    if set(artifact_map) != set(changed):
        _issue(errors, "PR_DIFF_NOT_FULLY_INVENTORIED",
               f"faltantes={sorted(set(changed)-set(artifact_map))}; extras={sorted(set(artifact_map)-set(changed))}")

    for activity in activities:
        if not isinstance(activity, dict):
            continue
        aid = str(activity.get("id", ""))
        unknown_artifacts = ref_set(activity.get("artifact_refs", []), f"{aid}:artifact_refs") - set(artifact_map)
        if unknown_artifacts:
            _issue(errors, "ACTIVITY_UNKNOWN_ARTIFACTS", f"{aid}:{sorted(unknown_artifacts)}")
        unknown_tests = ref_set(activity.get("test_refs", []), f"{aid}:test_refs") - {
            str(test.get("id")) for test in delivery.get("tests", [])
            if isinstance(test, dict) and test.get("id")
        }
        if unknown_tests:
            _issue(errors, "ACTIVITY_UNKNOWN_TESTS", f"{aid}:{sorted(unknown_tests)}")

    tests = delivery.get("tests", [])
    test_ids: set[str] = set()
    if not isinstance(tests, list):
        tests = []
    for row in tests:
        if not isinstance(row, dict) or not row.get("id"):
            _issue(errors, "INVALID_TEST_ROW", "Teste sem id.")
            continue
        tid = str(row["id"])
        if tid in test_ids:
            _issue(errors, "DUPLICATE_TEST", tid)
        test_ids.add(tid)
        for field in ("command", "expected", "observed", "result", "commit_sha"):
            if not _is_meaningful(row.get(field), 4):
                _issue(holds, "TEST_RESULT_FIELD_MISSING", f"{tid}:{field}")
        if row.get("result") != "PASS":
            _issue(holds, "TEST_NOT_PASSED", tid)
        if not row.get("criterion_refs") or ref_set(row.get("criterion_refs", []), f"{tid}:criterion_refs") - set(criterion_map):
            _issue(errors, "TEST_CRITERIA_INVALID", tid)
        if not row.get("evidence_refs"):
            _issue(holds, "TEST_WITHOUT_EVIDENCE", tid)
        check_refs(row.get("evidence_refs", []), tid)

    # Resolve criterion test links after all tests have been read.
    for cid, row in criterion_map.items():
        unknown_tests = ref_set(row.get("test_refs", []), f"{cid}:test_refs") - test_ids
        if unknown_tests:
            _issue(errors, "CRITERION_UNKNOWN_TESTS", f"{cid}:{sorted(unknown_tests)}")
        if row.get("test_refs") and not any(
            cid in test.get("criterion_refs", [])
            for test in tests if isinstance(test, dict)
        ):
            _issue(errors, "CRITERION_TEST_LINK_NOT_BIDIRECTIONAL", cid)

    # 5) Dependencies and certification guard.
    dependencies = delivery.get("dependencies", [])
    if not isinstance(dependencies, list):
        dependencies = []
    for row in dependencies:
        if not isinstance(row, dict) or not row.get("exec"):
            _issue(errors, "INVALID_DEPENDENCY_ROW", "Dependência sem EXEC.")
            continue
        dep = str(row["exec"])
        if dep != exec_id and dep not in (known_execs or set()):
            _issue(holds, "DEPENDENCY_NOT_PROVEN_IN_LEDGER", dep)
        if row.get("status") not in {"SATISFIED", "NOT_APPLICABLE"}:
            _issue(holds, "DEPENDENCY_NOT_SATISFIED", dep)
        if row.get("status") == "NOT_APPLICABLE" and not _is_meaningful(row.get("rationale"), 40):
            _issue(holds, "DEPENDENCY_N_A_WITHOUT_RATIONALE", dep)
    certification = delivery.get("certification", {})
    if not isinstance(certification, dict):
        certification = {}
    if certification.get("status") != "NOT_ISSUED" or certification.get("authorized") is not False:
        _issue(errors, "CERTIFICATION_GUARD_VIOLATION", "O validador não pode emitir nem autorizar certificado.")

    status = "FAIL" if errors else ("HOLD" if holds else "PASS_CANDIDATE")
    return {
        "status": status,
        "exec": exec_id,
        "standard": "EFX Delivery Standard v3 candidate",
        "errors": errors,
        "holds": holds,
        "counts": {
            "sections": len(section_map), "criteria": len(criterion_map),
            "activities": len(activities), "requirements": len(requirements),
            "artifacts": len(artifact_map), "tests": len(test_ids),
            "evidence": len(evidence_map), "claims": len(claims),
        },
        "semantic_review": "HUMAN_REQUIRED; automated traceability is not proof of semantic truth",
        "formal_closure": False,
        "certified": False,
        "canonical_writeback": False,
        "publication_authorized": False,
    }


def _ci_lookup(repo: str):
    def lookup(run_id: str) -> dict[str, Any] | None:
        try:
            env = os.environ.copy()
            if env.get("EFX_APPROVAL_TOKEN"):
                env.setdefault("GH_TOKEN", env["EFX_APPROVAL_TOKEN"])
            output = subprocess.check_output(
                ["gh", "run", "view", str(run_id), "--repo", repo,
                 "--json", "headSha,jobs"],
                stderr=subprocess.DEVNULL, text=True, timeout=20, env=env,
            )
            return json.loads(output)
        except (OSError, subprocess.SubprocessError, json.JSONDecodeError):
            return None
    return lookup
