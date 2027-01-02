"""Which cataloged Python functions the test suites actually call. A call is not proof of correctness."""
import argparse
import json
import os
import re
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
        outcome, suite_details, trace_errors, called = {}, {}, [], set()
        for suite in suites:
            before = set(Path(folder).glob('*.json'))
            if not (root / suite).is_dir():
                outcome[suite] = None
                suite_details[suite] = {'status': 'HOLD_MISSING_SUITE', 'tests': 0, 'trace_files': 0}
                continue
            failure_tests = []
            try:
                done = subprocess.run([sys.executable, '-B', '-m', 'unittest', 'discover', '-s', suite, '-p', 'test_*.py'],
                                      cwd=root, env=env, capture_output=True, text=True, timeout=timeout)
                outcome[suite] = done.returncode
                match = re.search(r'Ran (\d+) tests?', done.stderr)
                count = int(match.group(1)) if match else 0
                failure_tests = re.findall(r'(?m)^(?:FAIL|ERROR): ([^\n]+)$', done.stderr)
                skipped = re.search(r'skipped=(\d+)', done.stderr)
                status = 'PASS' if done.returncode == 0 and count else 'FAIL_SUITE'
                if status == 'PASS' and skipped and int(skipped.group(1)) == count:
                    status = 'HOLD_ALL_SKIPPED'
            except subprocess.TimeoutExpired:
                outcome[suite], count, status = None, 0, 'FAIL_TIMEOUT'
            fresh = set(Path(folder).glob('*.json')) - before
            if status == 'PASS' and not fresh:
                status = 'HOLD_MISSING_TRACE'
            suite_details[suite] = {'status': status, 'tests': count, 'trace_files': len(fresh), 'failure_tests': failure_tests}
        dumps = list(Path(folder).glob('*.json'))
        for dump in dumps:
            try:
                rows = json.loads(dump.read_text(encoding='utf-8'))
                if not isinstance(rows, list) or any(not isinstance(row, list) or len(row) != 2
                        or not isinstance(row[0], str) or not isinstance(row[1], int) for row in rows):
                    raise ValueError('INVALID_TRACE')
                called.update(tuple(row) for row in rows)
            except (OSError, ValueError, TypeError):
                trace_errors.append(dump.name)
    healthy = bool(suites) and all(row['status'] == 'PASS' for row in suite_details.values()) and not trace_errors and bool(called)
    executed, missing = [], []
    for record in records:
        hit = (record['path'], record['first_line']) in called
        (executed if hit else missing).append(f"{record['path']}:{record['name']}")
    return {'suite_returncodes': outcome, 'suite_details': suite_details, 'trace_errors': trace_errors,
            'runtime_gate_passed': healthy, 'processes_observed': len(dumps),
            'functions': len(records), 'executed': len(executed), 'not_observed': len(missing),
            'executed_functions': sorted(executed), 'not_observed_functions': sorted(missing),
            'limits': 'Processes started with a cleared environment or from a repository copy are not observed.',
            'status': 'CANDIDATE_RUNTIME_OBSERVATION' if healthy else 'HOLD_RUNTIME_COVERAGE', 'deletion_authorized': False,
            'certified': False, 'formal_closure': False}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', default='.')
    parser.add_argument('--output', required=True)
    args = parser.parse_args(argv)
    result = measure(args.root)
    Path(args.output).write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({k: v for k, v in result.items() if not k.endswith('_functions')}, ensure_ascii=False))
    return 0 if result['runtime_gate_passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
