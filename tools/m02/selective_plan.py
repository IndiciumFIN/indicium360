"""Read-only candidate disposition; never applies changes or authorizes deletion."""
import base64
import hashlib
import json
import argparse
from artifact_classification import classify


def digest(doc):
    return hashlib.sha256(json.dumps(doc,sort_keys=True,separators=(',',':')).encode()).hexdigest()


def collisions(plan):
    paths={base64.b64decode(r['path_b64'],validate=True) for r in plan['rows']}
    blocked=set()
    for p in paths:
        for i in range(1,len(p.split(b'/'))):
            parent=b'/'.join(p.split(b'/')[:i])
            if parent in paths: blocked.update((parent,p))
    return sorted(base64.b64encode(p).decode() for p in blocked)


def propose(repo, target, source):
    classification=classify(repo,target,source)
    rows=[]
    for row in classification['rows']:
        a,b=row['target'],row['source']
        state=row['classification']
        action={'IDENTICAL':'KEEP_TARGET','TARGET_ONLY':'KEEP_TARGET',
                'SOURCE_ONLY':'CANDIDATE_ADD','EXACT_CONTENT_CANDIDATE':'REVIEW_ALIAS',
                'DIVERGENT':'REVIEW_CONFLICT','MODE_CHANGED':'REVIEW_MODE'}[state]
        if b and (b['type']!='blob' or b['mode']=='120000' or b.get('lfs_pointer')):
            action='HOLD_EXTERNAL_OR_LINK'
        rows.append({'path_b64':row['path_b64'],'source':b,'target':a,
                     'action':action,'matching_target_paths':row['matching_target_paths'],
                     'apply_authorized':False,'deletion_authorized':False})
    blocked=collisions({'rows':rows})
    for row in rows:
        if row['path_b64'] in blocked:
            row['action']='HOLD_PATH_COLLISION'
    result={'path_collisions':blocked,'target':target,'source':source,'classification_sha256':classification['sha256'],
            'rows':rows,'apply_authorized':False,'deletion_authorized':False,
            'status':'CANDIDATE_NOT_APPLIED'}
    result['sha256']=digest(result)
    return result


def verify(repo, plan, target, source):
    """Caller must supply current independently resolved destination/source HEADs."""
    return plan==propose(repo,target,source)

def stage_additions(repo, plan, target, source, eligible_paths=None):
    """Build an isolated Git tree; no checkout, ref update, commit or publication."""
    import os, subprocess, tempfile
    from pathlib import Path
    from tree_inventory import inventory
    if not verify(repo, plan, target, source):
        raise ValueError('INVALID_OR_STALE_PLAN')
    if eligible_paths is not None:
        possible = {row['path_b64'] for row in plan['rows'] if row['action'] == 'CANDIDATE_ADD'}
        if not set(eligible_paths) <= possible:
            raise ValueError('INVALID_ADDITION_SCOPE')
        eligible_paths = set(eligible_paths)
    with tempfile.TemporaryDirectory() as tmp:
        env = dict(os.environ, GIT_INDEX_FILE=str(Path(tmp) / 'index'))
        def run(*args, data=None):
            return subprocess.check_output(['git', '-C', str(repo), *args],
                                           input=data, env=env, timeout=120)
        run('read-tree', target)
        additions = {}
        for row in plan['rows']:
            if (row['action'] != 'CANDIDATE_ADD' or
                    (eligible_paths is not None and row['path_b64'] not in eligible_paths)):
                continue
            item = row['source']
            path = base64.b64decode(row['path_b64'], validate=True)
            # Sensitive executable and policy paths require separate review.
            if (path.startswith((b'.github/', b'tools/', b'validators/', b'registers/'))
                    or path.lower().endswith((b'.py', b'.sh', b'.ps1', b'.js', b'.exe', b'.bat', b'.cmd', b'.dll', b'.msi', b'.vbs', b'.xlsm', b'.xlsb'))
                    or item['mode'] != '100644'):
                continue
            additions[row['path_b64']] = item
            run('update-index', '-z', '--index-info',
                data=item['mode'].encode()+b' '+item['sha'].encode()+b'\t'+path+b'\0')
        tree = run('write-tree').decode().strip()
        # Compare the complete tree, not just the newly staged paths.
        expected = {r['path_b64']: (r['mode'], r['sha']) for r in inventory(repo,target)['entries'] if r['type'] != 'tree'}
        expected.update({p:(r['mode'],r['sha']) for p,r in additions.items()})
        actual = {}
        for entry in run('ls-tree','-r','-z',tree).split(b'\0'):
            if entry:
                meta,path = entry.split(b'\t',1)
                mode,kind,oid = meta.decode().split()
                actual[base64.b64encode(path).decode()] = (mode,oid)
        if expected != actual:
            raise ValueError('CANDIDATE_TREE_RECONCILIATION_FAILED')
        return {'target':target,'source':source,'tree':tree,
                'additions':sorted(additions),'preserved_target':True,
                'publication_authorized':False,'deletion_authorized':False,
                'status':'CANDIDATE_TREE_VERIFIED'}


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('repo');p.add_argument('target');p.add_argument('source');a=p.parse_args()
    print(json.dumps(propose(a.repo,a.target,a.source),indent=2))
