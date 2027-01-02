"""Read-only comparison of immutable Git commits; no publication authority."""
import argparse, base64, hashlib, json, os, re, subprocess
from contextvars import ContextVar
from contextlib import contextmanager

_blob_budget=ContextVar("blob_budget",default=None)

@contextmanager
def blob_budget(limit):
    if type(limit) is not int or limit<=0: raise ValueError("INVALID_GLOBAL_BUDGET")
    state={"limit":limit,"reserved":0}
    token=_blob_budget.set(state)
    try: yield state
    finally: _blob_budget.reset(token)

def reserve_blob(size):
    state=_blob_budget.get()
    if state is not None:
        if state["reserved"]+size>state["limit"]: raise ValueError("HOLD_GLOBAL_BLOB_BUDGET")
        state["reserved"]+=size


def git(repo,*args, allowed=(0,)):
    env=dict(os.environ,GIT_NO_REPLACE_OBJECTS='1',GIT_NO_LAZY_FETCH='1',GIT_OPTIONAL_LOCKS='0')
    p=subprocess.run(['git','-c','safe.bareRepository=all','-C',str(repo),*args],capture_output=True,env=env,timeout=120)
    if p.returncode not in allowed: raise RuntimeError(p.stderr.decode(errors='replace'))
    return p.returncode,p.stdout

def compare(repo,target,source):
    def out(*a): return git(repo,*a)[1]
    width={b'sha1':40,b'sha256':64}[out('rev-parse','--show-object-format').strip()]
    for oid in (target,source):
        if not isinstance(oid,str) or not re.fullmatch('[0-9a-f]{%d}'%width,oid): raise ValueError('INVALID_COMMIT')
        if out('cat-file','-t',oid).strip()!=b'commit': raise ValueError('NOT_COMMIT')
    if out('rev-parse','--is-shallow-repository').strip()!=b'false': raise ValueError('SHALLOW_HISTORY')
    if out('for-each-ref','refs/replace/').strip(): raise ValueError('REPLACEMENT_REFS')
    graft=out('rev-parse','--path-format=absolute','--git-path','info/grafts').decode().strip()
    if os.path.isfile(graft) and os.path.getsize(graft): raise ValueError('GRAFTED_HISTORY')
    rc,bases=git(repo,'merge-base','--all',target,source,allowed=(0,1))
    def commits(a,b): return sorted(out('rev-list',a+'..'+b).decode().splitlines())
    ahead,behind=commits(target,source),commits(source,target)
    raw=out('diff-tree','--no-commit-id','--no-renames','--no-ext-diff','--no-textconv','-r','--raw','--no-abbrev','-z',target,source)
    fields=raw.split(b'\0'); rows=[]
    if fields[-1]!=b'' or (len(fields)-1)%2: raise ValueError('INVALID_DIFF')
    for i in range(0,len(fields)-1,2):
        oldmode,newmode,oldsha,newsha,status=fields[i].decode('ascii').lstrip(':').split()
        rows.append(dict(path_b64=base64.b64encode(fields[i+1]).decode(),old_mode=oldmode,new_mode=newmode,old_sha=oldsha,new_sha=newsha,status=status))
    relation='IDENTICAL' if target==source else 'AHEAD' if not behind else 'BEHIND' if not ahead else 'DIVERGED' if rc==0 else 'UNRELATED'
    result=dict(target=target,source=source,merge_bases=sorted(bases.decode().splitlines()),relation=relation,source_only=ahead,target_only=behind,ahead=len(ahead),behind=len(behind),tree_delta=rows,deletion_authorized=False)
    result['sha256']=hashlib.sha256(json.dumps(result,sort_keys=True,separators=(',',':')).encode()).hexdigest()
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('repo');p.add_argument('target');p.add_argument('source');a=p.parse_args();print(json.dumps(compare(a.repo,a.target,a.source),indent=2))
