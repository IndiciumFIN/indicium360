"""Execute com Python 3.10+ na raiz do projeto."""
import json
import re
from pathlib import Path

root = Path(__file__).resolve().parents[1]
base = root / "gestao"


def exigir(ok, detalhe):
    if not ok:
        raise ValueError(detalhe)


def ler(nome):
    return json.loads((base / (nome + ".json")).read_text(encoding="utf-8"))


def indexar(linhas, chave):
    indice = {x[chave]: x for x in linhas}
    exigir(indice and len(indice) == len(linhas), f"Lista vazia ou ID duplicado em {chave}")
    return indice


for p in (base, root / "homologacao"):
    for f in p.rglob("*"):
        exigir(f.suffix.lower() not in {".xls", ".xlsx", ".xlsb", ".xlsm", ".ods"}, str(f))

itens = indexar(ler("entregas"), "id")
vistos = set()
for codigo, item in itens.items():
    exigir(set(item["depende"]) <= vistos, f"Dependência ausente ou fora de ordem em {codigo}")
    exigir(item["estado"] in {"PENDENTE", "EM_CURSO", "BLOQUEADO", "CONCLUIDO"}, codigo)
    exigir(item["prioridade"] in {"P0","P1","P2"} and all(item[k] for k in
            ("responsavel", "aceite", "entrega")), codigo)
    if item["estado"] == "CONCLUIDO":
        exigir(item["evidencia"] and all(itens[d]["estado"] == "CONCLUIDO"
               for d in item["depende"]), f"Conclusão sem evidência ou dependência em {codigo}")
    vistos.add(codigo)
print("Entregas concluídas no plano:", sum(t["estado"] == "CONCLUIDO" for t in itens.values()), "/", len(itens))
