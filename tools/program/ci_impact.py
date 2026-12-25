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

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('base')
    parser.add_argument('head')
    parser.add_argument('output')
    args=parser.parse_args()
    Path(args.output).write_text(json.dumps(plan(args.base,args.head),indent=2)+'\n')
