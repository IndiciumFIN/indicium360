"""Compare baseline and candidate test evidence without inferring approval."""
import json
import sys

def assess(base, head, required):
    errors = []
    if not required or len(required)!=len(set(required)):
        errors.append("invalid required test universe")
    for label, report in (("baseline",base),("candidate",head)):
        if not report.get("commit") or not report.get("run_id"):
            errors.append(label+": missing provenance")
        rows = report.get("tests",[])
        ids = [r["id"] for r in rows]
        if len(ids)!=len(set(ids)):
            errors.append(label+": duplicate test")
    b = {r["id"]:r["status"] for r in base.get("tests",[])}
    h = {r["id"]:r["status"] for r in head.get("tests",[])}
    missing = sorted((set(required)|set(b))-set(h))
    regressions = sorted(k for k,v in b.items() if v=="PASS" and h.get(k)!="PASS")
    baseline_failures = sorted(k for k in required if b.get(k)!="PASS")
    candidate_failures = sorted(k for k in required if h.get(k)!="PASS")
    return dict(base_sha=base.get("commit"),head_sha=head.get("commit"),missing=missing,regressions=regressions,baseline_failures=baseline_failures,candidate_failures=candidate_failures,errors=errors,status="HOLD" if any((errors,missing,regressions,baseline_failures,candidate_failures)) else "PASS_REPORTED_TESTS",certification="NOT_INFERRED")

if __name__=="__main__":
    data=json.load(sys.stdin)
    report=assess(data["baseline"],data["candidate"],data["required"])
    print(json.dumps(report,indent=2))
    sys.exit(report["status"]!="PASS_REPORTED_TESTS")
