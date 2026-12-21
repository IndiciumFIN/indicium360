"""Validate historical candidate evidence without granting certification."""
import json
import re
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MASTER = ROOT / "efx/gestao/normalizacao/register/master.v0.2.0.json"


def git(*args):
    return subprocess.check_output(["git", "-C", str(ROOT), *args])


def validate_source(source, tree, read):
    path = source["source_path"]
    if not tree.get(path) or tree[path] != source["git_blob_sha"]:
        raise ValueError("Missing or changed blob: " + path)
    if not path.endswith(".json"):
        if path != ".github/workflows/efx-integrity.yml" or source.get("selector"):
            raise ValueError(path)
        return
    data = json.loads(read(path))
    version = re.search(r"\.v(\d+\.\d+\.\d+)\.json$", path)
    if version and data.get("version", data.get("register_version")) not in (
            version[1], version[1] + "-draft"):
        raise ValueError("Version mismatch: " + path)
    if source.get("selector"):
        for part in source["selector"].split("."):
            if not isinstance(data, dict) or part not in data:
                raise ValueError("Invalid selector: " + path + " " + part)
            data = data[part]
    if not data or not isinstance(data, (list, dict)):
        raise ValueError("Empty collection: " + path)
    if "identity" in source:
        ids = [row.get(source["identity"]) for row in data]
        if not all(ids) or len(ids) != len(set(ids)) or len(ids) != source.get("count", 4):
            raise ValueError("Invalid identities or count: " + path)
        if "field" in source and any(source["field"] not in row for row in data):
            raise ValueError("Missing field: " + path)


class MasterTests(unittest.TestCase):
    @unittest.skipUnless(Path(__file__).resolve().parents[1].name == "efx", "main namespace only")
    def test_candidates(self):
        master = json.loads(MASTER.read_text(encoding="utf-8"))
        self.assertEqual(master["version"], "0.2.0-draft")
        ref = master["observed_commit"]
        self.assertRegex(ref, r"^[0-9a-f]{40}$")
        git("merge-base", "--is-ancestor", ref, "HEAD")
        tree = {}
        for line in git("ls-tree", "-rz", ref, "--", "efx", ".github/workflows/efx-integrity.yml").split(b"\0"):
            if line:
                meta, path = line.decode().split("\t", 1)
                if meta.startswith("100"):
                    tree[path] = meta.split()[2]
        rows = master["records"]
        self.assertEqual([r["id"] for r in rows], [f"REG-{i:02}" for i in range(1, 31)])
        self.assertEqual([r["id"] for r in rows if not r["source_path"]], ["REG-14", "REG-18", "REG-30"])
        for row in rows:
            with self.subTest(domain=row["id"]):
                self.assertEqual(row["certification"], "NAO_CERTIFICADO")
                if not row["source_path"]:
                    self.assertEqual(row["status"], "PENDENTE")
                    self.assertTrue(row["gap"])
                    continue
                self.assertEqual(row["status"], "FONTE_CANDIDATA")
                sources = [row] + row.get("additional_sources", [])
                if row["id"] == "REG-26":
                    self.assertEqual([s["source_path"] for s in sources],
                                     [f"efx/gestao/registros/g{i}_casos.json" for i in (2, 3, 4)])
                    self.assertEqual([s["count"] for s in sources], [54, 146, 146])
                for source in sources:
                    validate_source(source, tree, lambda p: git("show", ref + ":" + p))

    def test_reject_bad_evidence(self):
        path = "efx/example.v1.0.0.json"
        source = dict(source_path=path, git_blob_sha="abc", selector="cases", identity="id", count=2)
        data = dict(version="1.0.0", cases=[{"id": "A"}, {"id": "B"}])
        def check(record, document):
            validate_source(record, {path: "abc"}, lambda _: json.dumps(document))
        check(source, data)
        for change in (dict(source_path="missing"), dict(git_blob_sha="bad"), dict(selector="unknown")):
            with self.assertRaises(ValueError):
                check({**source, **change}, data)
        for change in (dict(version="2.0.0"), dict(cases=[{"id": "A"}] * 2)):
            with self.assertRaises(ValueError):
                check(source, {**data, **change})
