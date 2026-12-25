"""Read-only classification using verified L02 inventories."""
import argparse, base64, hashlib, json
from collections import defaultdict
from tree_inventory import inventory
from commit_divergence import git, reserve_blob

def classify(repo, target, source, *, max_blob_bytes=32*1024*1024, max_total_bytes=128*1024*1024):
    if any(type(v) is not int or v <= 0 for v in (max_blob_bytes,max_total_bytes)):
        raise ValueError("INVALID_BUDGET")
    consumed=0
    # Reject replacement refs; L02 must use the actual pinned objects.
    if git(repo,'for-each-ref','refs/replace/')[1].strip():
        raise ValueError('REPLACEMENT_REFS')
    a,b=inventory(repo,target),inventory(repo,source)
    cache={}
    def index(doc):
        nonlocal consumed
        rows={}
        for x in doc['entries']:
            if x['type']=='tree': continue
            x=dict(x)
            if x['type']=='blob':
                oid=x['sha']
                if oid not in cache:
                    if x['size'] > max_blob_bytes: raise ValueError('HOLD_BLOB_SIZE_LIMIT')
                    if consumed+x['size'] > max_total_bytes: raise ValueError('HOLD_CLASSIFICATION_BUDGET')
                    reserve_blob(x['size'])
                    raw=git(repo,'cat-file','blob',oid)[1]
                    consumed+=len(raw)
                    header=b'blob '+str(len(raw)).encode()+b'\0'
                    if hashlib.new(doc['object_format'],header+raw).hexdigest()!=oid:
                        raise ValueError('BLOB_HASH_MISMATCH')
                    cache[oid]=(hashlib.sha256(raw).hexdigest(),len(raw),raw.startswith(b'version https://git-lfs.github.com/spec/v1\n'))
                x['content_sha256'],size,x['lfs_pointer']=cache[oid]
                if size!=x['size']: raise ValueError('SIZE_MISMATCH')
            else: x['content_sha256']=None
            rows[x['path_b64']]=x
        return rows
    old,new=index(a),index(b)
    def identity(x): return (x['type'],x['mode'],x['sha'])
    groups=defaultdict(list)
    for p,x in old.items(): groups[identity(x)].append(p)
    rows=[]
    for p in sorted(old.keys()|new.keys()):
        x,y=old.get(p),new.get(p)
        matches=[]
        if x and y:
            state='IDENTICAL' if identity(x)==identity(y) else 'MODE_CHANGED' if x['sha']==y['sha'] and x['type']==y['type'] else 'DIVERGENT'
        elif y:
            matches=sorted(groups.get(identity(y),[]))
            state='EXACT_CONTENT_CANDIDATE' if matches else 'SOURCE_ONLY'
        else: state='TARGET_ONLY'
        rows.append(dict(path_b64=p,target=x,source=y,classification=state,matching_target_paths=matches,manual_review=state!='IDENTICAL',deletion_authorized=False))
    result=dict(target=target,source=source,rows=rows,target_count=len(old),source_count=len(new),deletion_authorized=False)
    result['sha256']=hashlib.sha256(json.dumps(result,sort_keys=True,separators=(',',':')).encode()).hexdigest()
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('repo');p.add_argument('target');p.add_argument('source');a=p.parse_args();print(json.dumps(classify(a.repo,a.target,a.source),indent=2))
