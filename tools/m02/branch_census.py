"""Read-only remote branch census, candidate v0.1.0."""
import argparse, hashlib, json, re, subprocess

def parse(raw, isolated=False):
    branches = {}
    for line in raw.splitlines():
        fields = line.split('\t')
        if len(fields) != 2: raise ValueError('INVALID_REF_ROW')
        sha, ref = fields
        if not re.fullmatch(r'[0-9a-f]{40}|[0-9a-f]{64}', sha) or not ref.startswith('refs/heads/') or not ref[11:]:
            raise ValueError('INVALID_REF')
        if not sha.strip('0') or subprocess.run(['git','check-ref-format',ref],capture_output=True,timeout=10).returncode:
            raise ValueError('INVALID_REF_IDENTITY')
        if ref in branches: raise ValueError('DUPLICATE_REF')
        branches[ref] = sha
    if isolated:
        branches.pop('refs/heads/main', None)
        if 'refs/heads/ChuchuBeleza' not in branches: raise ValueError('MISSING_OPERATIONAL_BRANCH')
    elif not branches or 'refs/heads/main' not in branches: raise ValueError('MISSING_MAIN')
    if len({len(s) for s in branches.values()}) != 1: raise ValueError('MIXED_HASH_FORMAT')
    return dict(sorted(branches.items()))

def census(remote, isolated=False):
    def read():
        return parse(subprocess.run(['git','ls-remote','--heads','--',remote], check=True, capture_output=True, text=True, timeout=60).stdout, isolated=isolated)
    first, second = read(), read()
    if first != second: raise ValueError('UNSTABLE_REMOTE')
    return {'version':'0.1.0','branches':first,'count':len(first),'sha256':hashlib.sha256(json.dumps(first,sort_keys=True,separators=(',',':')).encode()).hexdigest(),'deletion_authorized':False}

def changes(old,new):
    return {'added':sorted(new.keys()-old.keys()),'removed':sorted(old.keys()-new.keys()),'modified':sorted(k for k in old.keys()&new.keys() if old[k]!=new[k])}

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('remote'); a=p.parse_args(); print(json.dumps(census(a.remote),indent=2))
