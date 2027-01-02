"""All-or-nothing candidate update of the registers in an isolated worktree."""
import copy
import json
import subprocess
import tempfile
from pathlib import Path

from tools.efx import counter
from tools.efx.executors import LEDGER, Repo

VALIDATORS = ('validators.validate_registers', 'validators.inventory_checkpoints')


def apply(document, operations):
    """Apply test/replace/add to a copy; any failure leaves the input untouched."""
    result = copy.deepcopy(document)
    for op in operations:
        parts = [p.replace('~1', '/').replace('~0', '~') for p in op['path'].split('/')[1:]]
        parent = result
        for part in parts[:-1]:
            parent = parent[int(part)] if isinstance(parent, list) else parent[part]
        key = int(parts[-1]) if isinstance(parent, list) else parts[-1]
        if op['op'] == 'test':
            if parent[key] != op['value']:
                raise ValueError('PATCH_TEST_FAILED:' + op['path'])
        elif op['op'] == 'replace':
            parent[key]
            parent[key] = op['value']
        elif op['op'] == 'add' and isinstance(parent, dict):
            parent[key] = op['value']
        else:
            raise ValueError('UNSUPPORTED_OPERATION:' + op['op'])
    return result


def proposals(root):
    """Ledger counter correction plus the derived register pointers."""
    from tools.execution.orchestrator import (register_candidates, reconciliation_diagnostics)
    repo = Repo(root)
    found = counter.reconcile(repo)
    ledger, plan = repo.ledger, repo.plan
    files = {}
    if found['patch']:
        index = max(i for i, e in enumerate(ledger['entries']) if e.get('completion_plan', {}).get('items'))
        files[LEDGER] = [{**op, 'path': f'/entries/{index}/completion_plan' + op['path']} for op in found['patch']]
    fixed = dict(plan, remaining=found['current']['open'])
    for row in register_candidates(Path(root), ledger, fixed, reconciliation_diagnostics(ledger, fixed)):
        if row['operations']:
            files[row['path']] = row['operations']
    from tools.efx.chk_gates import gate_operations
    concluded = gate_operations(ledger, root)
    if concluded:
        files.setdefault(LEDGER, []).extend(concluded)
    return files


def write(root, files):
    """Compute every output before writing any of them."""
    outputs = {}
    for path, operations in files.items():
        raw = (Path(root) / path).read_text(encoding='utf-8')
        updated = apply(json.loads(raw), operations)
        indent = 2 if '\n  "' in raw else None
        text = json.dumps(updated, ensure_ascii=False, indent=indent,
                          separators=None if indent else (',', ':'))
        outputs[path] = text + ('\n' if raw.endswith('\n') else '')
    for path, text in outputs.items():
        target = Path(root) / path
        temp = target.with_suffix('.tmp')
        temp.write_text(text, encoding='utf-8')
        temp.replace(target)
    return sorted(outputs)


def dry_run(root, export=None):
    def git(*args, cwd=root):
        return subprocess.check_output(['git', *args], cwd=cwd, stderr=subprocess.PIPE)
    with tempfile.TemporaryDirectory(prefix='efx-tx-') as temp:
        work = Path(temp) / 'work'
        git('worktree', 'add', '--detach', str(work), 'HEAD')
        try:
            files = proposals(work)
            operations = sum(o['op'] != 'test' for ops in files.values() for o in ops)
            changed = write(work, files)
            checks = {}
            for module in VALIDATORS:
                p = subprocess.run(['python3', '-B', '-m', module], cwd=work, capture_output=True,
                                   text=True, timeout=600)
                checks[module] = {'returncode': p.returncode, 'output': p.stdout[-2000:]}
            idempotent = not proposals(work)
            ok = idempotent and not any(c['returncode'] for c in checks.values())
            if ok and export:
                Path(export).mkdir(parents=True, exist_ok=True)
                for path in changed:
                    target = Path(export) / path
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes((work / path).read_bytes())
                (Path(export) / 'candidate.patch').write_bytes(git('diff', '--binary', cwd=work))
        finally:
            git('worktree', 'remove', '--force', str(work))
    return {'status': 'VALIDATED_CANDIDATE' if ok else 'ROLLED_BACK', 'idempotent': idempotent,
            'operations': operations, 'files': changed, 'validators': checks,
            'canonical_mutation': False}
