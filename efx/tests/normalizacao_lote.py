"""AUD-R13. Run from efx with python3 -B tests/normalizacao_lote.py [external.zip]."""
import csv
import hashlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import atividades as plan

CAT = "products/python/finance_python_core_catalog.v1.0.0.json"
PROFILES = {"E01": "pt-BR / ABNT2", "E02": "en-US / US",
            "E03": "pt-BR / US", "E04": "en-US / ABNT2"}


def read(path):
    return json.loads((ROOT / path).read_bytes())


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def run(*args):
    return subprocess.run([sys.executable, "-B", *args], cwd=ROOT, timeout=60,
                          capture_output=True, encoding="utf-8", errors="replace")


def queue():
    data = read("gestao/atividades.json")
    deliveries = read("gestao/entregas.json")
    registro = plan.ler(plan.ROOT / 'gestao/registros/execucao_tecnica.json')
    activities, groups = plan.validar(data, deliveries, tecnico=registro)
    tecnico = plan.validar_execucao_tecnica(activities, registro)
    result = []
    for entry in plan.fila_tecnica(activities, deliveries, groups, tecnico):
        key = entry["id"]
        item = activities[key]
        phase = ("Registrada" if item["estado"] == "CONCLUIDO" else
                 "Aceite pendente" if entry["aceite_proprio_pendente"] else
                 "Preparação permitida; evidência técnica pendente" if entry["dependencias_tecnicas"] else
                 "Execução técnica disponível; verificar ambiente")
        result.append({"ID": key, "Atividade": item["titulo"], "Estado": item["estado"],
                       "Executor": item["executor"], "Triagem": phase,
                       "Dependências técnicas": ", ".join(entry["dependencias_tecnicas"]),
                       "Homologação pendente": ", ".join(entry["homologacao_pendente"]),
                       "Critério": item["criterio"], "Arquivos previstos": ", ".join(item["escopo"]),
                       "Evidências registradas": ", ".join(item.get("evidencia", []))})
    return result, plan.progresso(data, deliveries, activities, groups)


def sessions():
    shortcuts = read("products/shortcuts/shortcuts.json")
    keys = {r["id"] for r in shortcuts}
    require(len(keys) == len(shortcuts) == 73, "Shortcut identity")
    docs = read("gestao/registros/matriz_g1.json")
    index = {(r["ID atalho"], r["Idioma"]): r for r in docs}
    require(len(index) == len(docs) == 146, "G1 pairs")
    seen = set()
    output = {}
    for gate in ("G2", "G3", "G4"):
        cases = read("gestao/registros/" + gate.lower() + "_casos.json")
        by_id = {r.get("id") or r["Caso ID"]: r for r in cases}
        require(len(by_id) == len(cases) == (54 if gate == "G2" else 146), gate)
        for env, profile in PROFILES.items():
            if (gate == "G4") != (env in ("E03", "E04")):
                continue
            proc = run("tools/session.py", gate, env)
            require(proc.returncode == 0, proc.stderr)
            rows = [json.loads(line) for line in proc.stdout.splitlines()]
            require(len(rows) == (27 if gate == "G2" else 73), gate + env)
            if gate != "G2":
                require({r["Atalho ID"] for r in rows} == keys, "Incomplete coverage")
            for row in rows:
                case, sid = row["Caso ID"], row["Atalho ID"]
                ref = by_id[case]
                doc = index[sid, profile.split()[0]]
                require(case not in seen and sid in keys and row["Ambiente"] == profile, case)
                require((ref.get("ambiente") or ref["Ambiente"]) == env, case)
                require((ref.get("atalho") or ref["Atalho ID"]) == sid, case)
                require(ref.get("documento", doc["Verificação"]) == doc["Verificação"], case)
                require(row["Referência documental"] == doc["Tecla na fonte"], case)
                require(row["Status funcional"] == "PENDENTE" and all(
                    row[field] is None for field in ("Executor", "Versão/build", "Resultado observado",
                                                      "Arquivo evidência", "SHA256")), case)
                seen.add(case)
            output[gate + "-" + env] = rows
    require(len(seen) == 346, "Duplicate or missing cases")
    return output


def lessons():
    items = read("products/learning/lessons.json")
    payments = [("TI", 100), ("RH", 80), ("TI", 50)]
    bills = [("SP", "Aberto"), ("SP", "Pago"), ("RJ", "Aberto")]
    entries = [("A", 25), ("A", 35), ("B", 10)]
    checks = {"FX01": sum(v for k, v in payments if k == "TI"),
              "FX02": bills.count(("SP", "Aberto")),
              "PQ01": len([v for v in (0, 10, -10) if v != 0]),
              "PQ02": sum(v for k, v in entries if k == "A")}
    require(len(items) == 4 and {r["id"]: r["answer"] for r in items} ==
            {k: str(v) for k, v in checks.items()}, "Lesson answer drift")
    return [{"ID": r["id"], "Dados sintéticos": r["goal"], "Expressão": r["code"],
             "Referência Python": checks[r["id"]], "Conferência": r["check"],
             "Resultado no Excel": ""} for r in items]


class BatchTests(unittest.TestCase):
    def test_sessions(self):
        self.assertEqual(len(sessions()), 6)

    def test_queue(self):
        rows, totals = queue()
        self.assertEqual(len(rows), sum(totals["atividades"].values()))
        self.assertEqual(len(rows), 41)

    def test_lesson_reference(self):
        self.assertEqual(len(lessons()), 4)

    def test_release_guard(self):
        if any(g["Status"] != "APROVADO" for g in read("gestao/registros/gates.json")):
            with tempfile.TemporaryDirectory() as outside:
                result = run("tools/release.py", outside)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("G1–G4 pendentes", result.stderr)

    def test_export_and_preservation(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "review.zip"
            export(path)
            before = path.read_bytes()
            with zipfile.ZipFile(path) as archive:
                risks = archive.read("03-riscos.csv").decode("utf-8-sig")
                records = list(csv.DictReader(io.StringIO(risks), delimiter=";"))
                self.assertEqual(len(records), 11)
                self.assertTrue(all(r["Casos G2"] for r in records))
            with self.assertRaises(FileExistsError):
                export(path)
            self.assertEqual(path.read_bytes(), before)

    def test_invalid_profiles(self):
        for gate, env in (("G2", "E03"), ("G3", "E04"), ("G4", "E01")):
            result = run("tools/session.py", gate, env)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("Combinação de ambiente e etapa inválida", result.stderr)


def sheet(rows):
    buf = io.StringIO(newline="")
    writer = csv.DictWriter(buf, fieldnames=list(rows[0]), delimiter=";")
    writer.writeheader()
    for row in rows:
        safe = {}
        for key, value in row.items():
            if isinstance(value, list):
                value = " | ".join(value)
            if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@")):
                value = "'" + value
            safe[key] = value
        writer.writerow(safe)
    return buf.getvalue().encode("utf-8-sig")


def export(destination):
    require(not destination.resolve().is_relative_to(ROOT), "Use an external path")
    rows, totals = queue()
    files = {"01-atividades.csv": sheet(rows), "02-exercicios.csv": sheet(lessons())}
    data = sessions()
    for key, cases in data.items():
        files["sessoes/" + key + ".jsonl"] = "".join(
            json.dumps(r, ensure_ascii=False) + "\n" for r in cases).encode()
        files["sessoes/" + key + ".csv"] = sheet(cases)
    risks = []
    for r in read("gestao/registros/riscos.json"):
        tech = r["Revisão técnica"]
        risks.append({"ID": r["ID"], "Atalho": r["Atalho"], "Risco": r["Risco"],
                      "Estado atual": r["Decisão"], "Tratamento": r["Tratamento"],
                      "Verificação": tech["ensaio"], "Proposta técnica": tech["proposta"],
                      "Casos G2": ", ".join(c["Caso ID"] for key in data if key.startswith("G2")
                                          for c in data[key] if c["Atalho ID"] == r["Atalho"]),
                      "Decisão humana": "", "Parecer": "", "Responsável": "", "Evidência": ""})
    files["03-riscos.csv"] = sheet(risks)
    files["04-revisao-python.csv"] = sheet([
        {"ID": item["canonical_id"], "Título": item["title"], "Estado": item["status"],
         "Quando evitar": item["finance"]["when_not_to_use"],
         "Limitações": item["assurance"]["limitations"], "Revisor": "", "Parecer": ""}
        for item in read(CAT)["items"]])
    files["05-ambientes.csv"] = sheet([{"ID": k, "Idioma e teclado previstos": v,
        "Sistema": "", "Excel e build": "", "Idioma verificado": "", "Layout verificado": "",
        "Executor": "", "Arquivo sintético": ""} for k, v in PROFILES.items()])
    files["06-acessibilidade.csv"] = sheet([{"Página": page, "Cenário": scenario,
        "Navegador e versão": "", "Tecnologia assistiva": "", "Observação": "",
        "Evidência": "", "Reteste": ""} for page in ("Consulta e detalhes", "Bancada")
        for scenario in ("Leitor de tela e foco", "Contraste", "Zoom 200%", "320 px", "390 px", "768 px")])
    files["resumo.json"] = json.dumps(dict(totals, funcional=plan.funcional()),
                                      indent=2, ensure_ascii=False).encode()
    files["LEIA-ME.txt"] = (
        "EFX | Roteiros de trabalho sem aprovação ou resultado presumido.\n"
        "Abra os CSV em UTF-8 com separador ponto e vírgula. Expressões iniciadas por sinais "
        "recebem apóstrofo de proteção. Trabalhe em cópias locais e use dados sintéticos.\n"
        "01 lista as dependências de atividade e entrega. O estado oficial permanece separado.\n"
        "03 registra propostas. Decida os 11 riscos e trate CTX-004 separadamente antes do G1. "
        "Preserve o identificador reservado até decisão documentada.\n"
        "Execute ensaios independentes sem aguardar aceite; use Excel real nas configurações "
        "de 05. Os CSV e JSONL de sessoes são duas representações dos mesmos 346 casos. "
        "Use a bancada para registrar resultados e validar anexos fora do Git.\n"
        "02 contém referências calculadas em Python. Valide direitos e demanda antes dos ensaios. "
        "04 exige revisor independente. Use 06 para testes manuais e registre as falhas.\n"
        "Liberação requer monitoramento, plano de reversão, matriz aprovada e decisão humana.\n"
    ).encode()
    files["SHA256SUMS.txt"] = "".join(hashlib.sha256(v).hexdigest() + "  " + k + "\n"
                                       for k, v in files.items()).encode()
    with zipfile.ZipFile(destination, "x", zipfile.ZIP_DEFLATED) as archive:
        for key, value in files.items():
            archive.writestr(key, value)
    with zipfile.ZipFile(destination) as archive:
        require(archive.testzip() is None and all(archive.read(k) == v for k, v in files.items()),
                "Archive verification failed")
    print(json.dumps(totals, ensure_ascii=False))


if __name__ == "__main__":
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(BatchTests)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    if not result.wasSuccessful():
        sys.exit(1)
    if len(sys.argv) == 2:
        export(Path(sys.argv[1]))
