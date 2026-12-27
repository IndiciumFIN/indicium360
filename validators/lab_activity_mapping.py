"""Candidate lab activity mapping validation."""
import json
from pathlib import Path
from validators.register_versions import latest

def validate(lab, registry):
    errors=[]
    # Adapt the M01 L06 candidate preflight to the existing mapping contract.
    # Empty/truncated scope cannot establish mapping completeness.
    try:
        entries=lab["entries"]
        rows=registry["mapping"]["entries"]
        activities=registry["activities"]
        if not all(isinstance(x, list) and x for x in (entries, rows, activities)):
            return ["EMPTY_OR_INVALID_SCOPE"]
        blobs=[x for x in entries if x["type"]=="blob"]
        if not blobs or lab.get("truncated", False) is not False:
            return ["EMPTY_OR_TRUNCATED_INVENTORY"]
        paths=[x["path"] for x in entries]
        if len(paths)!=len(set(paths)):
            errors.append("ARTIFACT_IDENTITY_MISMATCH")
        for path in paths + [x["path"] for x in rows]:
            if not isinstance(path,str) or not path or "\\" in path or "\x00" in path or any(p in ("",".","..") for p in path.split("/")):
                return ["INVALID_PATH"]
        for activity in activities:
            aid, refs=activity["id"], activity["artifact_refs"]
            if not isinstance(aid,str) or not aid.strip() or not isinstance(refs,list) or any(not isinstance(r,str) for r in refs):
                return ["INVALID_ACTIVITY_STRUCTURE"]
            if len(refs)!=len(set(refs)):
                errors.append("DUPLICATE_ARTIFACT_REFS:"+aid)
    except (KeyError,TypeError,AttributeError):
        return ["INVALID_STRUCTURE"]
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
