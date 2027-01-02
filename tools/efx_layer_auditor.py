#!/usr/bin/env python3
"""Read-only reconciliation of EFX criteria, H01-H16 and E01-E12.

The criterion population is derived from the official delivery matrix. Layer
memberships come from the Master Plan and must reconcile with Activity Linkage.
The auditor's own EXEC ownership is read from the file-ownership register.
Run with ``python3 -B -m tools.efx_layer_auditor`` from the repository root.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from tools.efx import delivery_matrix

HORIZONTAL_LAYERS = tuple(f"H{i:02d}" for i in range(1, 17))
VERTICAL_LAYERS = tuple(f"E{i:02d}" for i in range(1, 13))
CRITERIA = delivery_matrix.CRITERIA
EXECUTIONS = tuple(f"EXEC-{i:06d}" for i in range(1, 98))
EXPECTED_CRITERIA = len(EXECUTIONS) * len(CRITERIA)

HIGH_IMPACT_EXECS = {
    "EXEC-000074": 15,
    "EXEC-000064": 12,
    "EXEC-000075": 10,
    "EXEC-000094": 7,
    "EXEC-000093": 6,
    "EXEC-000067": 5,
}

LEDGER = Path("registers/execution/r.e.execution-ledger.register.json")
MASTER_PLAN = Path("planning/p.m.master-plan.plan.json")
ACTIVITY_LINKAGE = Path("registers/execution/r.e.activity-linkage.register.json")
FILE_OWNERSHIP = Path("registers/execution/r.e.file-ownership.register.json")
REQUIREMENT_DEPENDENCIES = Path("registers/execution/r.e.requirement-dependencies.register.json")
AUDITOR_PATH = "tools/efx_layer_auditor.py"
AUDITOR_EXECUTIONS = {
    "EXEC-000064",
    "EXEC-000069",
    "EXEC-000071",
    "EXEC-000073",
    "EXEC-000074",
    "EXEC-000075",
    "EXEC-000090",
    "EXEC-000091",
    "EXEC-000094",
}


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_json(path: Path) -> Any:
    if not path.is_file():
        raise FileNotFoundError(f"Arquivo obrigatório ausente: {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def index_by(rows: list[dict], key: str = "id") -> dict:
    if not isinstance(rows, list):
        raise ValueError(f"INVALID_ROWS:{key}")
    result = {}
    for row in rows:
        if not isinstance(row, dict) or key not in row:
            raise ValueError(f"INVALID_ROW:{key}")
        value = row[key]
        if value in result:
            raise ValueError(f"DUPLICATE_ID:{value}")
        result[value] = row
    return result


def _require_exec_refs(refs: Any, known_execs: set[str], source: str) -> list[str]:
    if not isinstance(refs, list) or any(not isinstance(ref, str) for ref in refs):
        raise ValueError(f"INVALID_EXECUTION_REFS:{source}")
    if len(set(refs)) != len(refs):
        raise ValueError(f"DUPLICATE_EXECUTION_REF:{source}")
    unknown = sorted(set(refs) - known_execs)
    if unknown:
        raise ValueError(f"UNKNOWN_EXECUTION_REF:{source}:{','.join(unknown)}")
    return sorted(refs)


def _criteria_population(matrix: dict) -> tuple[list[dict], dict[str, dict]]:
    executions = index_by(matrix.get("executions"), "id")
    if set(executions) != set(EXECUTIONS):
        raise ValueError("INVALID_EXECUTION_POPULATION")
    observations = []
    by_execution = {}
    for execution_id in EXECUTIONS:
        row = executions[execution_id]
        criteria = index_by(row.get("criteria"), "id")
        if set(criteria) != set(CRITERIA):
            raise ValueError(f"INVALID_CRITERION_POPULATION:{execution_id}")
        by_execution[execution_id] = criteria
        for criterion_id in CRITERIA:
            criterion = criteria[criterion_id]
            status = criterion.get("status")
            if not isinstance(status, str) or not status.strip():
                raise ValueError(f"MISSING_CRITERION_STATUS:{execution_id}/{criterion_id}")
            observations.append({
                "execution": execution_id,
                "criterion": criterion_id,
                "status": status,
                "closed": criterion.get("closed") is True,
                "evidence_count": len(criterion.get("evidence") or []),
            })
    if len(observations) != EXPECTED_CRITERIA:
        raise ValueError(f"INVALID_CRITERION_COUNT:{len(observations)}")
    return observations, by_execution


class LayerAuditor:
    def __init__(
        self,
        ledger_path: Path = LEDGER,
        matrix_path: Path | None = None,
        *,
        repo_root: Path | None = None,
    ):
        self.root = Path(repo_root or Path.cwd()).resolve()
        self.ledger_path = self._path(ledger_path)
        self.ledger = load_json(self.ledger_path)
        canonical_ledger = load_json(self._path(LEDGER))
        if self.ledger != canonical_ledger:
            raise ValueError("NONCANONICAL_LEDGER")
        self.matrix_path = self._path(matrix_path) if matrix_path else None
        self.matrix = load_json(self.matrix_path) if self.matrix_path else None
        self.delivery_matrix_path = self._path(delivery_matrix.REGISTER)
        self.plan_path = self._path(MASTER_PLAN)
        self.linkage_path = self._path(ACTIVITY_LINKAGE)
        self.ownership_path = self._path(FILE_OWNERSHIP)
        self.dependencies_path = self._path(REQUIREMENT_DEPENDENCIES)
        self.delivery_matrix = load_json(self.delivery_matrix_path)
        if self.delivery_matrix_path.read_text(encoding="utf-8") != delivery_matrix.render(self.root):
            raise ValueError("STALE_DELIVERY_MATRIX")
        self.plan = load_json(self.plan_path)
        self.linkage = load_json(self.linkage_path)
        self.ownership = load_json(self.ownership_path)
        self.dependencies = load_json(self.dependencies_path)

        self.executions = index_by(self.delivery_matrix.get("executions"), "id")
        if set(self.executions) != set(EXECUTIONS):
            raise ValueError("INVALID_EXECUTION_POPULATION")
        self.criteria, self.criteria_by_execution = _criteria_population(self.delivery_matrix)
        self.now = datetime.now(timezone.utc).isoformat()
        self.layer_rows = self._load_layer_matrices()
        self.auditor_ownership = self._load_auditor_ownership()

    def _path(self, path: Path | None) -> Path:
        candidate = Path(path)
        return candidate if candidate.is_absolute() else self.root / candidate

    def _load_layer_matrices(self) -> dict[str, dict[str, dict]]:
        links = (self.plan.get("identifier_reconciliation") or {}).get("links") or {}
        source_kinds = {"horizontal": "layer", "vertical": "vertical"}
        expected = {"horizontal": set(HORIZONTAL_LAYERS), "vertical": set(VERTICAL_LAYERS)}
        layer_rows = {}
        linkage_rows = self.linkage.get("bindings")
        if not isinstance(linkage_rows, list):
            raise ValueError("INVALID_ACTIVITY_LINKAGE")
        dependency_rows = index_by(self.dependencies.get("requirements"), "id")
        known_execs = set(self.executions)

        for orientation, source_kind in source_kinds.items():
            rows = links.get(source_kind)
            matrix = index_by(rows, "id")
            if set(matrix) != expected[orientation]:
                raise ValueError(f"INVALID_{orientation.upper()}_MATRIX")

            binding_kind = "LAYER" if orientation == "horizontal" else "VERTICAL"
            bindings = index_by(
                [row for row in linkage_rows if row.get("kind") == binding_kind],
                "id",
            )
            if set(bindings) != expected[orientation]:
                raise ValueError(f"INVALID_{orientation.upper()}_LINKAGE")

            layer_rows[orientation] = {}
            for layer_id, row in matrix.items():
                owner = row.get("owner")
                if owner not in known_execs:
                    raise ValueError(f"UNKNOWN_LAYER_OWNER:{layer_id}")
                refs = _require_exec_refs(row.get("execution_refs"), known_execs, layer_id)
                if owner not in refs:
                    raise ValueError(f"LAYER_OWNER_OUTSIDE_SCOPE:{layer_id}")

                binding = bindings[layer_id]
                if (binding.get("owner") != owner
                        or binding.get("official") is not True
                        or binding.get("disposition") != "RECONCILED"):
                    raise ValueError(f"LAYER_LINKAGE_MISMATCH:{layer_id}")

                dependency = dependency_rows.get(layer_id)
                if dependency is None:
                    raise ValueError(f"MISSING_LAYER_DEPENDENCY_ROW:{layer_id}")
                dependencies = dependency.get("depends_on")
                if not isinstance(dependencies, list):
                    raise ValueError(f"INVALID_LAYER_DEPENDENCIES:{layer_id}")
                if (any(not isinstance(item, str) or item not in dependency_rows
                        for item in dependencies)
                        or len(set(dependencies)) != len(dependencies)):
                    raise ValueError(f"UNRESOLVED_LAYER_DEPENDENCIES:{layer_id}")

                layer_rows[orientation][layer_id] = {
                    "owner": owner,
                    "execs": refs,
                    "dependencies": sorted(dependencies),
                    "status": row.get("status"),
                    "linkage_disposition": binding["disposition"],
                    "certified": (row.get("certified") is True
                                  and binding.get("certified") is True),
                }
        return layer_rows

    def _load_auditor_ownership(self) -> dict:
        rows = index_by(self.ownership.get("files"), "path")
        row = rows.get(AUDITOR_PATH)
        if row is None:
            raise ValueError("AUDITOR_OWNERSHIP_MISSING")
        refs = [row.get("owner")]
        consumers = row.get("consumer_execs")
        if not isinstance(consumers, list):
            raise ValueError("INVALID_AUDITOR_CONSUMERS")
        refs.extend(consumers)
        if any(not isinstance(ref, str) or ref not in self.executions for ref in refs):
            raise ValueError("INVALID_AUDITOR_EXECUTION_BINDING")
        if len(set(consumers)) != len(consumers):
            raise ValueError("DUPLICATE_AUDITOR_CONSUMER")
        if row.get("owner") != "EXEC-000071" or row.get("activity_ref") != row.get("owner"):
            raise ValueError("INVALID_AUDITOR_PRIMARY_OWNER")
        if set(refs) != AUDITOR_EXECUTIONS:
            missing = sorted(AUDITOR_EXECUTIONS - set(refs))
            extra = sorted(set(refs) - AUDITOR_EXECUTIONS)
            raise ValueError(f"AUDITOR_EXECUTION_BINDING_MISMATCH:missing={missing},extra={extra}")
        return {
            "path": AUDITOR_PATH,
            "owner": row["owner"],
            "consumers": sorted(consumers),
            "execution_refs": sorted(set(refs)),
        }

    def _collect_layer_links(self) -> dict[str, set[str]]:
        links: dict[str, set[str]] = defaultdict(set)
        for orientation in ("horizontal", "vertical"):
            for layer_id, row in self.layer_rows[orientation].items():
                links[layer_id].update(row["execs"])

        if self.matrix:
            for orientation in ("horizontal", "vertical"):
                supplemental = self.matrix.get(orientation, {})
                if not isinstance(supplemental, dict):
                    raise ValueError(f"INVALID_SUPPLEMENTAL_MATRIX:{orientation}")
                valid_layers = set(self.layer_rows[orientation])
                unknown = sorted(set(supplemental) - valid_layers)
                if unknown:
                    raise ValueError(f"UNKNOWN_SUPPLEMENTAL_LAYER:{','.join(unknown)}")
                for layer_id, data in supplemental.items():
                    if not isinstance(data, dict):
                        raise ValueError(f"INVALID_SUPPLEMENTAL_LAYER:{layer_id}")
                    refs = data.get("execs", data.get("exec_ids", []))
                    links[layer_id].update(_require_exec_refs(refs, set(self.executions), layer_id))
        return dict(links)

    def compute_coverage(self) -> dict:
        links = self._collect_layer_links()
        linked_execs = set().union(*links.values()) if links else set()
        orphan_execs = sorted(set(self.executions) - linked_execs)
        horizontal = self._coverage_by_layer("horizontal", links)
        vertical = self._coverage_by_layer("vertical", links)

        counts = Counter(row["status"].upper() for row in self.criteria)
        partial = sum(counts[status] for status in ("PARTIAL", "PARCIAL", "HOLD_PARTIAL"))
        approved = sum(counts[status] for status in ("APPROVED", "APROVADO", "CLOSED", "ENCERRADO"))
        return {
            "timestamp": self.now,
            "ledger_sha256": sha256_file(self.ledger_path),
            "delivery_matrix_sha256": sha256_file(self.delivery_matrix_path),
            "execution_count": len(self.executions),
            "criteria_summary": {
                "expected": EXPECTED_CRITERIA,
                "total_observed": len(self.criteria),
                "executions_with_criteria": len(self.criteria_by_execution),
                "partial": partial,
                "approved": approved,
                "pending": len(self.criteria) - partial - approved,
                "by_status": dict(sorted(counts.items())),
            },
            "criteria": self.criteria,
            "execs_linked_to_layers": len(linked_execs),
            "execs_orphan": orphan_execs,
            "orphan_count": len(orphan_execs),
            "coverage_pct": round(100.0 * len(linked_execs) / len(self.executions), 2),
            "horizontal": horizontal,
            "vertical": vertical,
            "horizontal_completed": sum(row["count"] > 0 for row in horizontal.values()),
            "vertical_completed": sum(row["count"] > 0 for row in vertical.values()),
            "horizontal_certified": sum(row["certified"] for row in horizontal.values()),
            "vertical_certified": sum(row["certified"] for row in vertical.values()),
            "auditor_ownership": self.auditor_ownership,
            "high_impact_execs": {
                eid: HIGH_IMPACT_EXECS[eid]
                for eid in HIGH_IMPACT_EXECS
                if eid in self.executions
            },
        }

    def _coverage_by_layer(self, orientation: str, links: dict[str, set[str]]) -> dict:
        return {
            layer_id: {
                **self.layer_rows[orientation][layer_id],
                "execs": sorted(links.get(layer_id, set())),
                "count": len(links.get(layer_id, set())),
                "status": "DEFINED" if links.get(layer_id) else "UNDEFINED_OR_EMPTY",
            }
            for layer_id in (HORIZONTAL_LAYERS if orientation == "horizontal" else VERTICAL_LAYERS)
        }

    def generate_recommendations(self, coverage: dict) -> list[dict]:
        recommendations = []
        if coverage["orphan_count"]:
            recommendations.append({
                "priority": "P0",
                "action": "RECONCILE_ORPHAN_EXECS",
                "detail": f"{coverage['orphan_count']} EXECs sem vínculo às matrizes H/E existentes",
                "items": coverage["execs_orphan"][:20],
            })
        if coverage["horizontal_completed"] < len(HORIZONTAL_LAYERS):
            recommendations.append({
                "priority": "P0",
                "action": "RECOVER_HORIZONTAL_SCOPE",
                "detail": "Camadas horizontais sem EXECs vinculadas",
            })
        if coverage["vertical_completed"] < len(VERTICAL_LAYERS):
            recommendations.append({
                "priority": "P0",
                "action": "RECOVER_VERTICAL_SCOPE",
                "detail": "Camadas verticais sem EXECs vinculadas",
            })
        if coverage["criteria_summary"]["approved"] == 0:
            recommendations.append({
                "priority": "P0",
                "action": "ZERO_FULLY_APPROVED_CRITERIA",
                "detail": "Nenhum critério integralmente aprovado; as lacunas permanecem abertas",
            })
        if coverage["horizontal_certified"] < len(HORIZONTAL_LAYERS) or \
                coverage["vertical_certified"] < len(VERTICAL_LAYERS):
            recommendations.append({
                "priority": "P0",
                "action": "LAYER_CERTIFICATION_PENDING",
                "detail": "Matrizes identificadas não estão certificadas; a definição não equivale a aceite",
            })
        recommendations.extend((
            {
                "priority": "P1",
                "action": "AUTOMATE_PROPAGATION",
                "detail": "Derivar as 28 matrizes H/E dos registros sem alterar aprovações",
            },
            {
                "priority": "P1",
                "action": "TRANSITIVE_INVALIDATION",
                "detail": "Mudanças em critérios ou artefatos devem invalidar controles dependentes",
            },
        ))
        return recommendations

    def full_report(self) -> dict:
        coverage = self.compute_coverage()
        return {
            "audit_meta": {
                "tool": "efx_layer_auditor",
                "version": "0.2.0-candidate",
                "timestamp": self.now,
                "ledger": str(self.ledger_path),
                "delivery_matrix": str(self.delivery_matrix_path),
                "layer_sources": [str(self.plan_path), str(self.linkage_path),
                                  str(self.dependencies_path)],
                "ownership_source": str(self.ownership_path),
                "read_only": True,
            },
            "coverage": coverage,
            "recommendations": self.generate_recommendations(coverage),
            "position_summary": {
                "horizontal_layers_defined": f"{coverage['horizontal_completed']}/16",
                "vertical_layers_defined": f"{coverage['vertical_completed']}/12",
                "horizontal_layers_certified": f"{coverage['horizontal_certified']}/16",
                "vertical_layers_certified": f"{coverage['vertical_certified']}/12",
                "exec_coverage_pct": coverage["coverage_pct"],
                "orphan_execs": coverage["orphan_count"],
                "criteria_observed": coverage["criteria_summary"]["total_observed"],
                "criteria_partial": coverage["criteria_summary"]["partial"],
                "criteria_approved": coverage["criteria_summary"]["approved"],
            },
        }


def main(argv=None):
    parser = argparse.ArgumentParser(description="EFX Layer Auditor (H01-H16 / E01-E12)")
    parser.add_argument("--ledger", type=Path, default=LEDGER)
    parser.add_argument("--matrix", type=Path, default=None,
                        help="Matriz suplementar; a matriz oficial é sempre carregada")
    parser.add_argument("--full-report", action="store_true")
    parser.add_argument("--output", type=Path, default=None)
    parser.add_argument("--markdown", action="store_true")
    args = parser.parse_args(argv)

    auditor = LayerAuditor(args.ledger, args.matrix)
    report = auditor.full_report()

    if args.output:
        output = Path(args.output)
        if not output.is_absolute():
            output = Path.cwd() / output
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n",
                          encoding="utf-8")
        print(f"Relatório gravado em {output}")

    if args.markdown or not args.output:
        position = report["position_summary"]
        print("\n# EFX Layer Audit — Resumo")
        print(f"- EXECs com critérios: **{position['criteria_observed']}** critérios")
        print(f"- Camadas horizontais definidas: **{position['horizontal_layers_defined']}**")
        print(f"- Camadas verticais definidas: **{position['vertical_layers_defined']}**")
        print(f"- Camadas horizontais certificadas: **{position['horizontal_layers_certified']}**")
        print(f"- Camadas verticais certificadas: **{position['vertical_layers_certified']}**")
        print(f"- Cobertura de EXECs nas matrizes: **{position['exec_coverage_pct']}%**")
        print(f"- EXECs órfãs: **{position['orphan_execs']}**")
        print(f"- Critérios parciais: **{position['criteria_partial']}**")
        print(f"- Critérios integralmente aprovados: **{position['criteria_approved']}**")
        print("\n## Recomendações prioritárias")
        for recommendation in report["recommendations"]:
            print(f"- [{recommendation['priority']}] {recommendation['action']}: "
                  f"{recommendation['detail']}")

    if args.full_report and not args.output:
        print("\n--- JSON completo ---")
        print(json.dumps(report, indent=2, ensure_ascii=False))

    if (report["coverage"]["orphan_count"] > 0
            or report["coverage"]["horizontal_completed"] < len(HORIZONTAL_LAYERS)
            or report["coverage"]["vertical_completed"] < len(VERTICAL_LAYERS)):
        sys.exit(2)
    sys.exit(0)


if __name__ == "__main__":
    main()
