"""Read-only inventory of a pinned Git commit, including non-UTF8 paths."""
import base64
import hashlib
import json
import re
from commit_divergence import git as safe_git


def git(repo, *args):
    return safe_git(repo,*args)[1]


def inventory(repo, commit):
    if git(repo,'for-each-ref','refs/replace/').strip(): raise ValueError('REPLACEMENT_REFS')
    fmt=git(repo,'rev-parse','--show-object-format').strip()
    width={b'sha1':40,b'sha256':64}[fmt]
    if not isinstance(commit,str) or not re.fullmatch('[0-9a-f]{%d}'%width,commit):
        raise ValueError('INVALID_COMMIT')
    if git(repo,'cat-file','-t',commit).strip()!=b'commit':
        raise ValueError('NOT_COMMIT')
    tree=git(repo,'rev-parse',commit+'^{tree}').decode().strip()
    raw=git(repo,'ls-tree','-r','-t','-l','-z',tree)
    if raw and not raw.endswith(b'\0'):
        raise ValueError('TRUNCATED_TREE')
    rows=[]; seen=set()
    for record in raw.split(b'\0')[:-1]:
        meta,path=record.split(b'\t',1)
        mode,kind,oid,size=meta.decode('ascii').split()
        if path in seen or not path or not re.fullmatch('[0-9a-f]{%d}'%width,oid):
            raise ValueError('INVALID_ENTRY')
        seen.add(path)
        if (mode,kind) not in {('040000','tree'),('100644','blob'),('100755','blob'),('120000','blob'),('160000','commit')}:
            raise ValueError('INVALID_MODE')
        row={'path':path.decode('utf-8','backslashreplace'),'path_b64':base64.b64encode(path).decode(),'mode':mode,'type':kind,'sha':oid,'size':None if size=='-' else int(size)}
        if kind=='blob' and (row['size'] is None or row['size']<0): raise ValueError('MISSING_BLOB_SIZE')
        rows.append(row)
    return {'commit':commit,'tree':tree,'object_format':fmt.decode(),'truncated':False,'entries':rows,'entry_count':len(rows),'blob_count':sum(x['type']=='blob' for x in rows),'tree_listing_sha256':hashlib.sha256(raw).hexdigest()}


def verify(repo, document):
    return inventory(repo,document['commit'])==document


if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('repo');p.add_argument('commit');a=p.parse_args()
    print(json.dumps(inventory(a.repo,a.commit),ensure_ascii=True,indent=2))
