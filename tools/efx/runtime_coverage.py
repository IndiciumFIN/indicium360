"""Which cataloged Python functions the test suites actually call. A call is not proof of correctness."""
import argparse
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from tools.efx.capability_inventory import census

SUITES = ('tools/efx', 'tools/m02', 'tools/program', 'tests')


def measure(root, suites=SUITES, timeout=900):
    root = Path(root).resolve()
    records = [r for r in census(root)['records'] if r['language'] == 'python' and r['kind'] == 'function']
    with tempfile.TemporaryDirectory() as folder:
        bootstrap = str(Path(__file__).resolve().parent / 'trace')
        env = dict(os.environ, EFX_TRACE_DIR=folder, EFX_TRACE_ROOT=str(root), PYTHONDONTWRITEBYTECODE='1',
                   PYTHONPATH=os.pathsep.join(filter(None, [bootstrap, str(root), os.environ.get('PYTHONPATH')])))
        outcome = {}
        for suite in suites:
            if (root / suite).is_dir():
                done = subprocess.run([sys.executable, '-B', '-m', 'unittest', 'discover', '-s', suite, '-p', 'test_*.py'],
                                      cwd=root, env=env, capture_output=True, timeout=timeout)
                outcome[suite] = done.returncode
        dumps = list(Path(folder).glob('*.json'))
        called = {tuple(row) for dump in dumps for row in json.loads(dump.read_text(encoding='utf-8'))}
    executed, missing = [], []
    for record in records:
        hit = (record['path'], record['first_line']) in called
        (executed if hit else missing).append(f"{record['path']}:{record['name']}")
    return {'suite_returncodes': outcome, 'processes_observed': len(dumps),
            'functions': len(records), 'executed': len(executed), 'not_observed': len(missing),
            'executed_functions': sorted(executed), 'not_observed_functions': sorted(missing),
            'limits': 'Processes started with a cleared environment or from a repository copy are not observed.',
            'status': 'CANDIDATE_RUNTIME_OBSERVATION', 'deletion_authorized': False,
            'certified': False, 'formal_closure': False}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', default='.')
    parser.add_argument('--output', required=True)
    args = parser.parse_args(argv)
    result = measure(args.root)
    Path(args.output).write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({k: v for k, v in result.items() if not k.endswith('_functions')}, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
