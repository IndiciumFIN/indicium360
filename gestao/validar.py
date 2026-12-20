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

g1 = indexar(ler("registros/matriz_g1"), "Verificação")
riscos = indexar(ler("registros/riscos"), "ID")
casos = indexar(ler("registros/g2_casos"), "Caso ID")
gates = indexar(ler("registros/gates"), "Gate")
ids = {f"SCT-XLS-WIN-{i:03d}" for i in range(1,74)}
exigir(len(g1) == 146 and {(x["ID atalho"], x["Idioma"]) for x in g1.values()}
       == {(i, l) for i in ids for l in ("pt-BR", "en-US")}, "Matriz documental incompleta")
exigir(set(gates) == {"G1","G2","G3","G4"}, "Gates")
exigir({x["Atalho"] for x in riscos.values()} <= {x["Atalho ID"] for x in casos.values()}, "Risco sem caso")
origem = ler("origem/v0.5.0")["abas"]
for aba, dados in [("RISCOS", riscos), ("G2_CASOS", casos), ("MATRIZ_G1", g1)]:
    exigir({r[0] for r in origem[aba][1:]} <= dados.keys(), aba + " perdeu IDs")
exigir({x["Ambiente"] for x in casos.values() if x["Atalho ID"].endswith("061")} == {"E01","E02"}, "Ctrl+F5")
for codigo, x in casos.items():
    exigir(x["Atalho ID"] in ids and x["Ambiente"] in {"E01", "E02"}, codigo)
    exigir(x["Status funcional"] in {"PENDENTE","PASSOU","FALHOU","BLOQUEADO"}, codigo)
    if x["Status funcional"] != "PENDENTE":
        exigir(all(x[k] for k in ("Executor","Versão/build","Resultado observado","Arquivo evidência"))
               and re.fullmatch("[a-fA-F0-9]{64}", x["SHA256"] or ""), codigo + " sem evidência")
aprovados = sum(x["Status funcional"] == "PASSOU" for x in casos.values())
print("G2 registrados:", sum(x["Status funcional"] != "PENDENTE" for x in casos.values()),
      "aprovados:", aprovados, "total:", len(casos), "riscos:", len(riscos))
for i in range(1,5):
    g = gates[f"G{i}"]
    exigir(g["Status"] in {"PENDENTE","BLOQUEADO","APROVADO"}, g["Gate"])
    if g["Status"] == "APROVADO":
        exigir(g["Aprovação"] and g["Evidência"] and (i == 1 or gates[f"G{i-1}"]["Status"] == "APROVADO"), g["Gate"])
        if i == 2:
            exigir(aprovados == len(casos), "Piloto incompleto")
    exigir(itens[f"E0{i+3}"]["estado"] != "CONCLUIDO" or g["Status"] == "APROVADO", g["Gate"])
    print(g["Gate"], g["Status"])
