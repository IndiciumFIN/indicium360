"""Discover ahead candidates from complete local Git objects; never certify a diff."""
import json
import subprocess
import sys
from pathlib import Path

def assess(root, state):
    def git(*args):
        return subprocess.check_output(["git","-C",str(root),*args])
    branches = state["branches"]
    main = [b["head_sha"] for b in branches if b["name"]=="main"]
    if len(main)!=1:
        raise ValueError("missing or ambiguous main")
    baseline = main[0]
    result = []
    for b in branches:
        if b["name"]=="main":
            continue
        head = b["head_sha"]
        behind,ahead = map(int,git("rev-list","--left-right","--count",baseline+"..."+head).split())
        if not ahead:
            continue
        ancestor = git("merge-base",baseline,head).decode().strip()
        paths = git("diff","--no-renames","--name-status","-z",ancestor,head).split(b"\0")
        if paths[-1]!=b"" or (len(paths)-1)%2:
            raise ValueError("invalid diff stream")
        changes = [{"status":paths[i].decode("ascii"),"path":paths[i+1].decode("utf-8","surrogateescape")} for i in range(0,len(paths)-1,2)]
        prs = [p["number"] for p in state["prs"] if p["head"]==b["name"] and p["head_sha"]==head and p["state"]=="open"]
        result.append(dict(branch=b["name"],base_sha=baseline,head_sha=head,merge_base=ancestor,ahead=ahead,behind=behind,changes=changes,prs=prs,status="CANDIDATE_ONLY",regression="PENDING",integration="HOLD"))
    return result

if __name__=="__main__":
    state=json.load(sys.stdin)
    print(json.dumps(assess(Path(__file__).resolve().parents[2],state),indent=2))
