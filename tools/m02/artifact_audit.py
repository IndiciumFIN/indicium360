"""Static, read-only audit of pinned Git artifacts. No candidate code is executed."""
import ast, base64, hashlib, json, re
from commit_divergence import git as safe_git, reserve_blob
from pathlib import PurePosixPath
from tree_inventory import inventory

def unique(pairs):
    result={}
    for k,v in pairs:
        if k in result: raise ValueError('DUPLICATE_JSON_KEY')
        result[k]=v
    return result

def audit(repo, commit, max_bytes=4*1024*1024, max_total_bytes=128*1024*1024):
    if type(max_bytes) is not int or type(max_total_bytes) is not int or min(max_bytes,max_total_bytes)<=0: raise ValueError("INVALID_BUDGET")
    consumed=0
    def git(*args):
        return safe_git(repo,*args)[1]
    if git('for-each-ref','refs/replace/').strip(): raise ValueError('REPLACEMENT_REFS')
    doc=inventory(repo,commit); rows=[]; groups={}
    for entry in doc['entries']:
        if entry['type']=='tree': continue
        path=base64.b64decode(entry['path_b64'],validate=True)
        name=path.decode('utf-8','surrogateescape'); p=PurePosixPath(name)
        groups.setdefault(name.casefold(),[]).append(entry['path_b64'])
        findings=[]; checks=[]; digest=None
        if entry['type']=='commit': findings.append('HOLD_SUBMODULE')
        elif entry['size']>max_bytes: findings.append('HOLD_SIZE_LIMIT')
        elif consumed+entry['size']>max_total_bytes: findings.append('HOLD_TOTAL_BUDGET')
        else:
            reserve_blob(entry['size'])
            consumed+=entry['size']
            raw=git('cat-file','blob',entry['sha']); digest=hashlib.sha256(raw).hexdigest()
            if len(raw)!=entry['size'] or hashlib.new(doc['object_format'],b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()!=entry['sha']:
                raise ValueError('BLOB_IDENTITY_MISMATCH')
            checks.append('BLOB_VERIFIED')
            if entry['mode']=='120000': findings.append('HOLD_SYMLINK_REVIEW')
            elif raw.startswith(b'version https://git-lfs.github.com/spec/v1\n'): findings.append('HOLD_LFS_CONTENT')
            elif p.suffix.lower() in ('.json','.py','.yaml','.yml','.md','.sh','.sql','.html','.js','.ts'):
                try:
                    content=raw.decode('utf-8-sig')
                    if not content.strip(): findings.append('EMPTY_TEXT')
                    if p.suffix.lower()=='.json':
                        json.loads(content,object_pairs_hook=unique,parse_constant=lambda x: (_ for _ in ()).throw(ValueError('NONFINITE_JSON'))); checks.append('JSON_PARSED')
                    elif p.suffix.lower()=='.py': ast.parse(content); checks.append('PYTHON_AST_PARSED')
                    else: findings.append('HOLD_FORMAT_VALIDATOR')
                except (UnicodeError,ValueError,SyntaxError,RecursionError): findings.append('INVALID_SYNTAX_OR_ENCODING')
            else: findings.append('HOLD_UNSUPPORTED_FORMAT')
        rows.append({'path_b64':entry['path_b64'],'path':entry['path'],'blob_sha':entry['sha'],'sha256':digest,'checks':checks,'findings':findings,'functional_status':'NOT_TESTED'})
    collisions={p for paths in groups.values() if len(paths)>1 for p in paths}
    for row in rows:
        if row['path_b64'] in collisions: row['findings'].append('CASE_COLLISION')
    return {'commit':commit,'tree':doc['tree'],'rows':rows,'count':len(rows),'finding_count':sum(bool(r['findings']) for r in rows),'bytes_processed':consumed,'functional_approval':False,'deletion_authorized':False}

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('repo');p.add_argument('commit');a=p.parse_args();r=audit(a.repo,a.commit);print(json.dumps(r,indent=2));raise SystemExit(2 if r['finding_count'] else 0)
