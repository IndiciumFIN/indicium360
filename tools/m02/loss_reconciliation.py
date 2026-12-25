"""Reconcile pinned source and original target against actual destination objects."""
import argparse,json
from selective_plan import verify,digest
from artifact_classification import classify

def reconcile(repo,plan,target,source,result,*,destinations=None):
    if not verify(repo,plan,target,source): raise ValueError('INVALID_OR_STALE_PLAN')
    # Reuse verified content identities from L04, never trust proposed actions.
    observed=classify(repo,result,source)
    final={r['path_b64']:r['target'] for r in observed['rows'] if r['target']}
    def identity(x): return tuple(x.get(k) for k in ('type','mode','sha','content_sha256'))
    # Explicit mapping is a candidate claim, not semantic approval.
    destinations={} if destinations is None else destinations
    if not isinstance(destinations,dict): raise ValueError('INVALID_DESTINATIONS')
    valid={(side,r['path_b64']) for r in plan['rows'] for side in ('source','target') if r[side] is not None}
    if any(k not in valid or not isinstance(v,str) or v not in final for k,v in destinations.items()):
        raise ValueError('INVALID_DESTINATION_MAPPING')
    rows=[]
    for r in plan['rows']:
        p=r['path_b64']; actual=final.get(p)
        for side in ('source','target'):
            expected=r[side]
            if expected is None: continue
            dest=destinations.get((side,p),p)
            actual=final.get(dest)
            external=expected['type']!='blob' or expected['mode']=='120000' or expected.get('lfs_pointer')
            same=actual is not None and identity(actual)==identity(expected)
            state='HOLD_EXTERNAL_OR_LINK' if external else 'VERIFIED_EXACT' if same else 'MISSING' if actual is None else 'DIVERGENT'
            if state=='VERIFIED_EXACT' and dest!=p: state='VERIFIED_ALTERNATE_BYTES'
            rows.append(dict(side=side,path_b64=p,destination_path_b64=dest,expected=expected,observed=actual,status=state))
    counts={s:sum(r['status']==s for r in rows) for s in ('VERIFIED_EXACT','VERIFIED_ALTERNATE_BYTES','MISSING','DIVERGENT','HOLD_EXTERNAL_OR_LINK')}
    expected_paths={r['path_b64'] for r in plan['rows']}
    extra=sorted(set(final)-expected_paths-set(destinations.values()))
    out=dict(source=source,original_target=target,result=result,plan_sha256=plan['sha256'],rows=rows,counts=counts,unexpected_paths=extra,all_exact=bool(rows) and counts['VERIFIED_EXACT']==len(rows) and not extra,alternate_review_required=bool(destinations),deletion_authorized=False)
    out['sha256']=digest(out)
    return out

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('repo');p.add_argument('plan');p.add_argument('target');p.add_argument('source');p.add_argument('result');a=p.parse_args()
    with open(a.plan,encoding='utf8') as f: plan=json.load(f)
    report=reconcile(a.repo,plan,a.target,a.source,a.result);print(json.dumps(report,indent=2));raise SystemExit(0 if report['all_exact'] else 1)
