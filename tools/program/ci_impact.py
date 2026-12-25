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
    ordered = sorted(groups,key=lambda g:(g['candidate_priority'],g['id']))
    return {'mode':'SHADOW','required_execution':'FULL',
            'risk':'HIGH' if impact.get('mode')=='FULL' else 'UNQUALIFIED',
            'test_groups':ordered,
            'matrix_candidate':{'include':[{'suite':g['id'],'priority':g['candidate_priority']} for g in ordered]},
            'mandatory_gate_candidates':['workflow-integrity','repository-regression','program-regression','repository-audit','evidence-integrity','register-transaction-proof'],
            'skip_authorized':False,'kernel_gate_authority_verified':False,
            'coverage_equivalence_verified':False}


def kernel_contract(root):
    """Pin existing interfaces; discovery is not authorization."""
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from validators.dependency_fingerprints import fingerprint_file, fingerprint
    paths = ('validators/dependency_fingerprints.py','tools/execution/orchestrator.py',
             'registers/execution/r.e.execution-ledger.register.json',
             'registers/work-status/r.w.artifact-work-status.register.json',
             'planning/p.m.master-plan.plan.json')
    try:
        inputs = {p:fingerprint_file(Path(root)/p) for p in paths}
    except (ValueError,OSError):
        return {'status':'HOLD_MISSING_INTERFACE','required_execution':'FULL','skip_authorized':False}
    return {'status':'CANDIDATE','interfaces':inputs,'fingerprint':fingerprint('ci-kernel-contract',inputs),
            'semantic_qualification':False,'required_execution':'FULL','skip_authorized':False}


def evidence_cache_candidate(contract, impact):
    """Compute a cache identity only; never restore unqualified evidence."""
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from validators.dependency_fingerprints import fingerprint, digest_bytes
    if contract.get('status') != 'CANDIDATE' or not impact.get('head'):
        return {'status':'HOLD_MISSING_IDENTITY','restore_authorized':False}
    inputs={'kernel':contract['fingerprint'],
            'commit':digest_bytes(impact['head'].encode()),
            'plan':digest_bytes(json.dumps(impact['execution_plan'],sort_keys=True).encode())}
    return {'status':'KEY_CANDIDATE','key':fingerprint('ci-evidence-cache',inputs),
            'restore_authorized':False,'required_execution':'FULL',
            'qualification_required':['authenticated_provenance','complete_dependency_manifest',
                                      'environment_identity','successful_gate_evidence','equivalence_certification']}


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('base')
    parser.add_argument('head')
    parser.add_argument('output')
    args=parser.parse_args()
    impact = plan(args.base,args.head)
    impact['execution_plan'] = execution_plan(impact)
    impact['kernel_contract'] = kernel_contract(Path(__file__).resolve().parents[2])
    impact['evidence_cache'] = evidence_cache_candidate(impact['kernel_contract'],impact)
    Path(args.output).write_text(json.dumps(impact,indent=2)+'\n')
