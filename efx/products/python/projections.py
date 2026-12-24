"""Candidate read-only projections; no editorial approval inferred."""
import json
from pathlib import Path

SOURCE = Path(__file__).with_name("finance_python_core_catalog.v1.0.0.json")
MODES = ("SMART", "EFX", "FAMILIAR")

def load_catalog():
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    ids = [x["canonical_id"] for x in data["items"]]
    if len(ids) != len(set(ids)) or any(x["source_layer"] != "CORE_EXTRACTED" for x in data["items"]):
        raise ValueError("Invalid core identity or layer")
    return data

def project(mode, catalog=None):
    if mode not in MODES:
        raise ValueError("Unknown projection")
    data = load_catalog() if catalog is None else catalog
    rows = []
    for item in data["items"]:
        row = {"canonical_id": item["canonical_id"], "source_layer": item["source_layer"],
               "status": item["status"], "title": item["title"]}
        if mode == "SMART":
            row["search_intent"] = item["search_intent"]
            row["python"] = item["python"]
        elif mode == "EFX":
            row["finance"] = item["finance"]
            row["assurance"] = item["assurance"]
            row["execution"] = item["execution"]
        else:
            row["education"] = item["education"]
            row["summary"] = item["summary"]
        rows.append(row)
    return {"mode": mode, "source": data["manifest"]["catalog_id"],
            "version": data["manifest"]["version"], "status": "CANDIDATE",
            "items": rows, "extensions": [
                dict(x, source_layer="FINANCE_EXTENSION", status="BACKLOG")
                for x in data["finance_extension_backlog"]]}

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=MODES)
    print(json.dumps(project(parser.parse_args().mode), ensure_ascii=False, indent=2))
