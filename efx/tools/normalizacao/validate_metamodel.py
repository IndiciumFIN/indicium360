"""Validate observed register contracts against their declared source blobs."""
import json
import subprocess
import sys
from pathlib import Path

def validate(root, model):
    root = Path(root).resolve()
    git_root = Path(subprocess.check_output(["git","-C",str(root),"rev-parse","--show-toplevel"],text=True).strip()).resolve()
    namespace = root.relative_to(git_root).as_posix()
    prefix = "" if namespace == "." else namespace + "/"
    errors = []
    names = [e["name"] for e in model["entities"]]
    if len(names) != len(set(names)):
        errors.append("duplicate entity")
    for rel in model["relationships"]:
        if rel["child"] not in names or rel["parent"] not in names:
            errors.append("unknown relationship endpoint")
    for source in model["sources"]:
        path = source["path"]
        try:
            raw = subprocess.check_output(["git","-C",str(root),"cat-file","blob",source["blob_sha"]])
            data = json.loads(raw)
            current = subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD:"+prefix+path]).decode().strip()
            if current != source["blob_sha"]:
                errors.append("stale source: "+path)
            actual = {k: "array" if isinstance(v,list) else "null" if v is None else "boolean" if isinstance(v,bool) else "object" if isinstance(v,dict) else "number" if isinstance(v,(int,float)) else "string" for k,v in data.items()}
            expected = {f["name"]:f["type"] for f in source["fields"]}
            if actual != expected:
                errors.append("field contract mismatch: "+path)
        except (ValueError, KeyError, subprocess.CalledProcessError):
            errors.append("invalid source: "+path)
    return errors

if __name__ == "__main__":
    root = Path(__file__).resolve().parents[2]
    model = json.loads((root/"gestao/normalizacao/register/metamodel.v0.1.0.json").read_text(encoding="utf-8"))
    errors = validate(root,model)
    print(json.dumps({"errors":errors,"scope":"observed top-level contracts only"},indent=2))
    sys.exit(bool(errors))
