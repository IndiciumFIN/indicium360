"""Shadow-mode impact planner: never reduces required execution."""
import argparse
import json
import subprocess
from pathlib import Path

def plan(base, head, root='.'):
    def git(*args):
        return subprocess.check_output(['git','-C',str(root),*args])
    try:
        for ref in (base,head):
            git('rev-parse','--verify',ref+'^{commit}')
        paths=sorted(set(p.decode('utf-8','surrogateescape') for p in
            git('diff','--no-renames','--name-only','-z',base,head,'--').split(bytes([0])) if p))
    except (subprocess.CalledProcessError,ValueError):
        return {'mode':'FULL','reason':'UNVERIFIED_BASELINE','shadow':True,'required_execution':'FULL'}
    groups=sorted({p.split('/')[0] for p in paths})
    critical=any(p.startswith(('.github/','tools/','validators/','registers/','planning/')) for p in paths)
    mode='FULL' if critical or not paths else 'TARGETED_CANDIDATE'
    return {'base':base,'head':head,'changed_paths':paths,'components':groups,
            'mode':mode,'reason':'CRITICAL_OR_EMPTY' if mode=='FULL' else 'DEPENDENCY_QUALIFICATION_REQUIRED',
            'shadow':True,'required_execution':'FULL','dependency_coverage_verified':False}

def resolve_dependency_impact(old_graph, old_digests, new_graph, new_digests):
    """Compare transitive identities using the canonical fingerprint validator."""
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from validators.dependency_fingerprints import transitive_fingerprints, detect_changes
    try:
        old = transitive_fingerprints(old_graph, old_digests)
        new = transitive_fingerprints(new_graph, new_digests)
        direct = detect_changes(old_digests, new_digests)
        transitive = detect_changes(old, new)
    except (ValueError, TypeError):
        return {'status':'HOLD_INVALID_DEPENDENCIES','required_execution':'FULL','reuse_authorized':False}
    impacted = sorted(set().union(*transitive.values()))
    return {'status':'CANDIDATE','direct':direct,'transitive':transitive,
            'impacted':impacted,'required_execution':'FULL','reuse_authorized':False,
            'graph_completeness_verified':False}


def execution_plan(impact):
    """Propose test groups without granting authority to skip any gate."""
    paths = impact.get('changed_paths', [])
    groups = [
        {'id':'repository-regression','command':['python3','-B','-m','unittest','discover','-s','tools/m02'],
         'candidate_priority':0 if any(p.startswith('tools/m02/') for p in paths) else 1},
        {'id':'program-regression','command':['python3','-B','-m','unittest','discover','-s','tools/program'],
         'candidate_priority':0 if any(p.startswith(('tools/program/','validators/')) for p in paths) else 1},
    ]
    return {'mode':'SHADOW','required_execution':'FULL',
            'test_groups':sorted(groups,key=lambda g:(g['candidate_priority'],g['id'])),
            'skip_authorized':False,'kernel_gate_authority_verified':False,
            'coverage_equivalence_verified':False}


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('base')
    parser.add_argument('head')
    parser.add_argument('output')
    args=parser.parse_args()
    impact = plan(args.base,args.head)
    impact['execution_plan'] = execution_plan(impact)
    Path(args.output).write_text(json.dumps(impact,indent=2)+'\n')
