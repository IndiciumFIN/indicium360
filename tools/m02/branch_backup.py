"""Backup visible branch history in an isolated mirror; never delete refs."""
import hashlib, json, subprocess, tempfile, os, re
from pathlib import Path
from branch_census import census
from tree_inventory import inventory

def run(*args):
    return subprocess.check_output(
        ['git', '-c', 'safe.bareRepository=all', *map(str,args)],
        stderr=subprocess.PIPE,
        timeout=180,
        env={**os.environ, 'GIT_NO_REPLACE_OBJECTS':'1','GIT_NO_LAZY_FETCH':'1','GIT_OPTIONAL_LOCKS':'0'}
    )

def sha(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()

def tags(remote):
    result={}
    for line in run('ls-remote','--tags','--refs','--',remote).decode().splitlines():
        oid,ref=line.split('\t')
        if not re.fullmatch(r'[0-9a-f]{40}|[0-9a-f]{64}',oid) or not oid.strip('0') or not ref.startswith('refs/tags/') or ref in result:
            raise ValueError('INVALID_TAG')
        run('check-ref-format',ref)
        result[ref]=oid
    return dict(sorted(result.items()))

def assert_isolated_refs(repo):
    refs = run('-C', repo, 'for-each-ref', '--format=%(refname)').decode().splitlines()
    if 'refs/heads/main' in refs or any(not ref.startswith(('refs/heads/', 'refs/tags/')) for ref in refs):
        raise ValueError('BACKUP_SCOPE_VIOLATION')


def restore(bundle, expected, digest, expected_tags=None, isolated=False):
    if sha(bundle)!=digest: raise ValueError('BUNDLE_HASH_MISMATCH')
    with tempfile.TemporaryDirectory() as tmp:
        repo=Path(tmp)/'restored.git'
        run('clone','--mirror','--',Path(bundle).resolve(),repo)
        run('-C',repo,'fsck','--full','--strict')
        if isolated: assert_isolated_refs(repo)
        actual=census(str(repo), isolated=isolated)['branches']
        if expected_tags is not None and tags(str(repo))!=expected_tags: raise ValueError('RESTORED_TAGS_MISMATCH')
        if actual!=expected: raise ValueError('RESTORED_REFS_MISMATCH')
        return {ref:inventory(repo,oid)['tree'] for ref,oid in actual.items()}

def backup(remote, output, isolated=False):
    output=Path(output).resolve()
    if output.exists(): raise FileExistsError(output)
    before=census(remote, isolated=isolated)['branches']; before_tags=tags(remote)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        repo=Path(tmp)/'mirror.git'; bundle=Path(tmp)/'backup.bundle'
        if isolated:
            run('init', '--bare', repo)
            refspecs = [ref + ':' + ref for ref in sorted(set(before) | set(before_tags))]
            run('-C', repo, 'fetch', '--no-tags', '--', remote, *refspecs)
            run('-C', repo, 'symbolic-ref', 'HEAD', 'refs/heads/ChuchuBeleza')
            assert_isolated_refs(repo)
        else:
            run('clone','--mirror','--no-local','--',remote,repo)
        if census(str(repo), isolated=isolated)['branches']!=before: raise ValueError('CLONE_REFS_MISMATCH')
        if tags(str(repo))!=before_tags: raise ValueError('CLONE_TAGS_MISMATCH')
        run('-C',repo,'fsck','--full','--strict')
        trees={ref:inventory(repo,oid)['tree'] for ref,oid in before.items()}
        run('-C',repo,'bundle','create',bundle,*before.keys(),*before_tags.keys())
        run('-C',repo,'bundle','verify',bundle)
        digest=sha(bundle)
        if restore(bundle,before,digest,before_tags, isolated=isolated)!=trees: raise ValueError('RESTORED_TREES_MISMATCH')
        if census(remote, isolated=isolated)['branches']!=before or tags(remote)!=before_tags: raise ValueError('REMOTE_CHANGED')
        # Atomic no-overwrite publication on same filesystem.
        import os
        os.link(bundle,output)
    return {'branches':before,'tags':before_tags,'trees':trees,'sha256':digest,'status':'RESTORED_VISIBLE_BRANCHES','external_content_verified':False,'deletion_authorized':False}

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('remote');p.add_argument('output');a=p.parse_args()
    print(json.dumps(backup(a.remote,a.output),indent=2))
