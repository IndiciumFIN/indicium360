"""Read-only gate: recompute local evidence; never authorize deletion."""
from branch_census import census
from branch_backup import restore, sha, tags
from loss_reconciliation import reconcile
from selective_plan import digest
from commit_divergence import git, compare

def evaluate(repo, remote, source_ref, target_ref, original_target, plan, bundle, backup_report):
    before=census(remote)['branches']; before_tags=tags(remote)
    if source_ref==target_ref or source_ref=='refs/heads/main' or source_ref not in before or target_ref not in before:
        raise ValueError('INVALID_BRANCH_SCOPE')
    source,result=before[source_ref],before[target_ref]
    holds=[]
    report=reconcile(repo,plan,original_target,source,result)
    if not report['all_exact']: holds.append('RECOVERY_INCOMPLETE')
    compare(repo,result,source)  # reject shallow or grafted history before ancestry
    ancestry,_=git(repo,'merge-base','--is-ancestor',source,result,allowed=(0,1))
    if ancestry: holds.append('SOURCE_HISTORY_NOT_IN_TARGET')
    if backup_report['branches']!=before: holds.append('BACKUP_REFS_STALE')
    if backup_report.get('tags')!=before_tags: holds.append('BACKUP_TAGS_STALE_OR_UNVERIFIED')
    trees=restore(bundle,backup_report['branches'],backup_report['sha256'],backup_report.get('tags'))
    if trees!=backup_report['trees']: holds.append('BACKUP_TREE_MISMATCH')
    if census(remote)['branches']!=before or tags(remote)!=before_tags: holds.append('REMOTE_CHANGED')
    # External and platform metadata are not authenticated by L09.
    holds.extend(['EXTERNAL_CONTENT_AND_PLATFORM_METADATA_UNVERIFIED','CANONICAL_GATES_AND_AUTHORIZATION_UNVERIFIED'])
    out=dict(source_ref=source_ref,target_ref=target_ref,source=source,result=result,
             reconciliation_sha256=report['sha256'],bundle_sha256=sha(bundle),
             holds=holds,local_checks_pass=not any(h in holds for h in ('RECOVERY_INCOMPLETE','SOURCE_HISTORY_NOT_IN_TARGET','BACKUP_REFS_STALE','BACKUP_TREE_MISMATCH','BACKUP_TAGS_STALE_OR_UNVERIFIED','REMOTE_CHANGED')),
             eligible=False,deletion_authorized=False,status='HOLD')
    out['sha256']=digest(out)
    return out
