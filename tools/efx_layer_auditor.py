#!/usr/bin/env python3
"""
efx_layer_auditor.py — Auditoria e reconciliação de camadas horizontais (H01–H16)
e verticais (E01–E12) do EFX.

Uso típico (read-only, candidato):
  python3 -B tools/efx_layer_auditor.py --ledger registers/execution/r.e.execution-ledger.register.json
  python3 -B tools/efx_layer_auditor.py --full-report --output audit/layers-2027-01-02.json

Alinhado ao pipeline candidate-only de tools/efx.
Não realiza writes em registers canônicos sem --authorize-write (desabilitado por padrão).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

# ---------------------------------------------------------------------------
# Constantes canônicas do perímetro EFX
# ---------------------------------------------------------------------------

HORIZONTAL_LAYERS = [f"H{i:02d}" for i in range(1, 17)]  # H01–H16
VERTICAL_LAYERS   = [f"E{i:02d}" for i in range(1, 13)]  # E01–E12
ALL_LAYERS        = HORIZONTAL_LAYERS + VERTICAL_LAYERS

# EXECs de maior impacto transversal (auditoria 02/01/2027)
HIGH_IMPACT_EXECS = {
    "EXEC-000074": 15,
    "EXEC-000064": 12,
    "EXEC-000075": 10,
    "EXEC-000094": 7,
    "EXEC-000093": 6,
    "EXEC-000067": 5,
}

LEDGER_DEFAULT = Path("registers/execution/r.e.execution-ledger.register.json")


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_json(path: Path) -> Any:
    if not path.is_file():
        raise FileNotFoundError(f"Arquivo obrigatório ausente: {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def index_by(rows: list[dict], key: str = "id") -> dict:
    result = {}
    for row in rows:
        k = row.get(key)
        if k is None:
            continue
        if k in result:
            raise ValueError(f"DUPLICATE_ID:{k}")
        result[k] = row
    return result


# ---------------------------------------------------------------------------
# Núcleo de análise de camadas
# ---------------------------------------------------------------------------

class LayerAuditor:
    def __init__(self, ledger_path: Path, matrix_path: Path | None = None):
        self.ledger_path = ledger_path
        self.ledger = load_json(ledger_path)
        self.matrix = load_json(matrix_path) if matrix_path and matrix_path.is_file() else None
        self.entries = self.ledger.get("entries", [])
        self.exec_index = index_by(self.entries, key="id") if self.entries else {}
        self.now = datetime.now(timezone.utc).isoformat()

    def _collect_layer_links(self) -> dict[str, set[str]]:
        """Retorna {layer_id: set(exec_ids)} a partir do Ledger e/ou matriz."""
        links: dict[str, set[str]] = defaultdict(set)

        # 1. Vínculos explícitos no Ledger
        for entry in self.entries:
            eid = entry.get("id") or entry.get("exec_id")
            layers = entry.get("layers") or entry.get("layer_bindings") or []
            if isinstance(layers, str):
                layers = [layers]
            for layer in layers:
                if layer in ALL_LAYERS:
                    links[layer].add(eid)

        # 2. Matriz explícita (se fornecida)
        if self.matrix:
            for layer, data in self.matrix.get("horizontal", {}).items():
                if layer in HORIZONTAL_LAYERS:
                    for eid in data.get("execs", data.get("exec_ids", [])):
                        links[layer].add(eid)
            for layer, data in self.matrix.get("vertical", {}).items():
                if layer in VERTICAL_LAYERS:
                    for eid in data.get("execs", data.get("exec_ids", [])):
                        links[layer].add(eid)

        return dict(links)

    def compute_coverage(self) -> dict:
        links = self._collect_layer_links()
        total_execs = len(self.exec_index)
        linked_execs = set()
        for eids in links.values():
            linked_execs.update(eids)

        orphan_execs = sorted(set(self.exec_index) - linked_execs)

        h_coverage = {
            layer: {
                "execs": sorted(links.get(layer, [])),
                "count": len(links.get(layer, [])),
                "status": "DEFINED" if layer in links else "UNDEFINED_OR_EMPTY",
            }
            for layer in HORIZONTAL_LAYERS
        }
        v_coverage = {
            layer: {
                "execs": sorted(links.get(layer, [])),
                "count": len(links.get(layer, [])),
                "status": "DEFINED" if layer in links else "UNDEFINED_OR_EMPTY",
            }
            for layer in VERTICAL_LAYERS
        }

        partial_criteria = 0
        approved_criteria = 0
        pending_criteria = 0
        for entry in self.entries:
            criteria = entry.get("criteria") or entry.get("checks") or []
            for c in criteria:
                status = (c.get("status") or c.get("qualification") or "").upper()
                if status in ("PARTIAL", "PARCIAL", "HOLD_PARTIAL"):
                    partial_criteria += 1
                elif status in ("APPROVED", "APROVADO", "CLOSED", "ENCERRADO"):
                    approved_criteria += 1
                else:
                    pending_criteria += 1

        return {
            "timestamp": self.now,
            "ledger_sha256": sha256_file(self.ledger_path),
            "total_execs": total_execs,
            "execs_linked_to_layers": len(linked_execs),
            "execs_orphan": orphan_execs,
            "orphan_count": len(orphan_execs),
            "coverage_pct": round(100.0 * len(linked_execs) / total_execs, 2) if total_execs else 0.0,
            "horizontal": h_coverage,
            "vertical": v_coverage,
            "horizontal_completed": sum(1 for v in h_coverage.values() if v["count"] > 0 and v["status"] == "DEFINED"),
            "vertical_completed": sum(1 for v in v_coverage.values() if v["count"] > 0 and v["status"] == "DEFINED"),
            "criteria_summary": {
                "partial": partial_criteria,
                "approved": approved_criteria,
                "pending": pending_criteria,
                "total_observed": partial_criteria + approved_criteria + pending_criteria,
            },
            "high_impact_execs": {
                eid: HIGH_IMPACT_EXECS[eid]
                for eid in HIGH_IMPACT_EXECS
                if eid in self.exec_index
            },
        }

    def generate_recommendations(self, coverage: dict) -> list[dict]:
        recs = []

        if coverage["orphan_count"] > 0:
            recs.append({
                "priority": "P0",
                "action": "RECONCILE_ORPHAN_EXECS",
                "detail": f"{coverage['orphan_count']} EXECs sem vínculo a nenhuma camada H/E",
                "items": coverage["execs_orphan"][:20],  # amostra
            })

        undefined_h = [k for k, v in coverage["horizontal"].items() if v["status"] != "DEFINED"]
        if undefined_h:
            recs.append({
                "priority": "P0",
                "action": "RECOVER_HORIZONTAL_SCOPE",
                "detail": "Camadas horizontais sem definição explícita de escopo/EXEC",
                "items": undefined_h,
            })

        undefined_v = [k for k, v in coverage["vertical"].items() if v["status"] != "DEFINED"]
        if undefined_v:
            recs.append({
                "priority": "P0",
                "action": "RECOVER_VERTICAL_SCOPE",
                "detail": "Camadas verticais sem definição explícita",
                "items": undefined_v,
            })

        if coverage["criteria_summary"]["approved"] == 0:
            recs.append({
                "priority": "P0",
                "action": "ZERO_FULLY_APPROVED_CRITERIA",
                "detail": "Nenhum critério com aprovação integral — foco no microlote 4.5.3–4.5.5",
            })

        if coverage["coverage_pct"] < 50:
            recs.append({
                "priority": "P1",
                "action": "RAISE_LAYER_COVERAGE",
                "detail": f"Cobertura atual de EXECs nas matrizes: {coverage['coverage_pct']}% (meta ≥ 95%)",
            })

        recs.append({
            "priority": "P1",
            "action": "AUTOMATE_PROPAGATION",
            "detail": "Implementar atualização derivada: conclusão de critério → recalculo automático das 28 camadas + Master/Ledger/Counter",
        })

        recs.append({
            "priority": "P1",
            "action": "TRANSITIVE_INVALIDATION",
            "detail": "Mudança em critério/artefato deve reabrir controles afetados (dependências transitivas)",
        })

        return recs

    def full_report(self) -> dict:
        coverage = self.compute_coverage()
        recommendations = self.generate_recommendations(coverage)
        return {
            "audit_meta": {
                "tool": "efx_layer_auditor",
                "version": "0.1.0-candidate",
                "timestamp": self.now,
                "ledger": str(self.ledger_path),
                "read_only": True,
            },
            "coverage": coverage,
            "recommendations": recommendations,
            "position_summary": {
                "horizontal_layers_defined": f"{coverage['horizontal_completed']}/16",
                "vertical_layers_defined": f"{coverage['vertical_completed']}/12",
                "exec_coverage_pct": coverage["coverage_pct"],
                "orphan_execs": coverage["orphan_count"],
                "criteria_partial": coverage["criteria_summary"]["partial"],
                "criteria_approved": coverage["criteria_summary"]["approved"],
            },
        }


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="EFX Layer Auditor (H01–H16 / E01–E12)")
    parser.add_argument("--ledger", type=Path, default=LEDGER_DEFAULT)
    parser.add_argument("--matrix", type=Path, default=None,
                        help="Opcional: arquivo de matriz de camadas (JSON)")
    parser.add_argument("--full-report", action="store_true")
    parser.add_argument("--output", type=Path, default=None)
    parser.add_argument("--markdown", action="store_true")
    args = parser.parse_args()

    auditor = LayerAuditor(args.ledger, args.matrix)
    report = auditor.full_report()

    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n")
        print(f"Relatório gravado em {args.output}")

    if args.markdown or not args.output:
        pos = report["position_summary"]
        print("\n# EFX Layer Audit — Resumo")
        print(f"- Camadas horizontais definidas: **{pos['horizontal_layers_defined']}**")
        print(f"- Camadas verticais definidas: **{pos['vertical_layers_defined']}**")
        print(f"- Cobertura de EXECs nas matrizes: **{pos['exec_coverage_pct']}%**")
        print(f"- EXECs órfãs: **{pos['orphan_execs']}**")
        print(f"- Critérios parciais: **{pos['criteria_partial']}**")
        print(f"- Critérios integralmente aprovados: **{pos['criteria_approved']}**")
        print("\n## Recomendações prioritárias")
        for r in report["recommendations"]:
            print(f"- [{r['priority']}] {r['action']}: {r['detail']}")

    if args.full_report and not args.output:
        print("\n--- JSON completo ---")
        print(json.dumps(report, indent=2, ensure_ascii=False))

    # Exit code útil para CI
    if report["coverage"]["orphan_count"] > 0 or report["coverage"]["horizontal_completed"] < 16:
        sys.exit(2)  # incompleto
    sys.exit(0)


if __name__ == "__main__":
    main()
