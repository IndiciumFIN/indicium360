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

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('repo');p.add_argument('target');p.add_argument('source');a=p.parse_args()
    print(json.dumps(propose(a.repo,a.target,a.source),indent=2))
