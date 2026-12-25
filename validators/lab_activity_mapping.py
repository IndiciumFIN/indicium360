"""Candidate lab activity mapping validation."""
import json
from pathlib import Path
from validators.register_versions import latest

def validate(lab, registry):
    errors=[]
    blobs=[x for x in lab["entries"] if x["type"]=="blob"]
    rows=registry["mapping"]["entries"]
    activities=registry["activities"]
    expected={x["path"]:x["sha"] for x in blobs}
    actual={x["path"]:x["blob_sha"] for x in rows}
    ids={x["id"] for x in activities}
    if len(expected)!=len(blobs) or len(actual)!=len(rows) or actual!=expected:
        errors.append("ARTIFACT_IDENTITY_MISMATCH")
    if registry["mapping"]["source_commit"]!=lab["source_commit"]:
        errors.append("SOURCE_COMMIT_MISMATCH")
    if len(ids)!=len(activities):
        errors.append("DUPLICATE_ACTIVITY")
    if any(x["activity_ref"] not in ids or x["status"]!="CANDIDATE" for x in rows):
        errors.append("INVALID_MAPPING")
    for activity in activities:
        refs=activity["artifact_refs"]
        mapped=[x["path"] for x in rows if x["activity_ref"]==activity["id"]]
        if sorted(refs)!=sorted(mapped):
            errors.append("REVERSE_MAPPING_MISMATCH:"+activity["id"])
        if activity["approval"]!="PENDING":
            errors.append("UNAUTHORIZED_APPROVAL:"+activity["id"])
    return errors

def main():
    root=Path(__file__).resolve().parents[1]
    lab=json.loads((root/"registers/lab-inventory.v0.1.0.json").read_text(encoding="utf-8"))
    registry=json.loads(latest(root,"activity-registry").read_text(encoding="utf-8"))
    errors=validate(lab,registry)
    print(json.dumps({"status":"FAIL" if errors else "PASS_CANDIDATE","errors":errors}))
    return int(bool(errors))

if __name__=="__main__":
    raise SystemExit(main())
