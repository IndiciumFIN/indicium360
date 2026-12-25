"""Read-only consolidated diagnostics, with explicit unresolved gates."""
import argparse, base64, json
from branch_census import census
from tree_inventory import inventory
from commit_divergence import compare, blob_budget
from artifact_audit import audit
from dependency_graph import analyze
from selective_plan import propose, digest, collisions
from loss_reconciliation import reconcile
from branch_backup import backup, tags
from closure_gate import evaluate

def diagnose(repo,remote,target_ref,source_ref,declarations,original_target=None,bundle=None,*,max_global_blob_bytes=512*1024*1024):
    with blob_budget(max_global_blob_bytes) as budget:
        report=_diagnose(repo,remote,target_ref,source_ref,declarations,original_target,bundle)
        report["blob_budget"]=dict(budget)
        report.pop("sha256",None)
        report["sha256"]=digest(report)
        return report

def _diagnose(repo,remote,target_ref,source_ref,declarations,original_target=None,bundle=None):
    snapshot=census(remote); tag_snapshot=tags(remote); refs=snapshot['branches']
    if source_ref==target_ref or source_ref=='refs/heads/main' or not {source_ref,target_ref}<=refs.keys():
        raise ValueError('INVALID_SCOPE')
    source,result=refs[source_ref],refs[target_ref]; target=original_target or result
    divergence=compare(repo,target,source)
    plan=propose(repo,target,source)
    report={'G01':snapshot,'G02':{s:inventory(repo,s) for s in sorted({target,source,result})},'G03':divergence,'G04':plan['classification_sha256'],'G05':{s:audit(repo,s) for s in sorted({target,source,result})},'G06':analyze(repo,source,declarations),'G07':plan,'G07_path_collisions':collisions(plan),'G08':reconcile(repo,plan,target,source,result)}
    if bundle is not None:
        report['G09']=backup(remote,bundle)
        report['G10']=evaluate(repo,remote,source_ref,target_ref,target,plan,bundle,report['G09'])
    else:
        report['G09']={'status':'HOLD_NO_BACKUP'};report['G10']={'status':'HOLD_NO_BACKUP'}
    if census(remote)!=snapshot or tags(remote)!=tag_snapshot: raise ValueError('REMOTE_CHANGED')
    report['visible_tags']=tag_snapshot
    report['development_holds']=['SPECIALIZED_VALIDATORS_INCOMPLETE','DEPENDENCY_EXTRACTION_INCOMPLETE','GLOBAL_NON_BLOB_BUDGET_INCOMPLETE','MATERIALIZATION_INCOMPLETE','EXTERNAL_BACKUP_UNVERIFIED','CANONICAL_CI_UNVERIFIED']
    report['l12_release_authorized']=False
    report.update(status='HOLD',formal_gates_approved=0,deletion_authorized=False,publication_authorized=False)
    report['sha256']=digest(report)
    return report

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('repo');p.add_argument('remote');p.add_argument('target_ref');p.add_argument('source_ref');p.add_argument('declarations');p.add_argument('--original-target');p.add_argument('--bundle');a=p.parse_args()
    with open(a.declarations,encoding='utf8') as f: declarations=json.load(f)
    print(json.dumps(diagnose(a.repo,a.remote,a.target_ref,a.source_ref,declarations,a.original_target,a.bundle),indent=2));raise SystemExit(2)
