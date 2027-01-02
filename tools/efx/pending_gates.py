"""Conditions for the three gates that are still open. Nothing here closes or certifies."""
import subprocess
from collections import Counter
from pathlib import Path

from tools.efx.chk_gates import measure
from tools.efx.delivery_matrix import _closed, build
from tools.efx.qualification import CRITERION_ROUTES
from validators.dependency_fingerprints import fingerprint_file


def _head(root):
    return subprocess.check_output(['git', '-C', str(root), 'rev-parse', 'HEAD'], text=True).strip()


def criterion_closure(root):
    """A criterion closes only through the existing rule. None do on this tree."""
    by_status, by_mode, by_criterion = Counter(), Counter(), Counter()
    closable = 0
    executions = build(root)['executions']
    for execution in executions:
        for criterion in execution['criteria']:
            status = criterion.get('status') or 'ABSENT'
            by_status[status] += 1
            by_criterion[criterion['id']] += 0 if _closed(criterion, root) else 1
            if _closed(criterion, root):
                closable += 1
            else:
                by_mode[CRITERION_ROUTES[criterion['id']][1]] += 1
    return {
        'observed': sum(by_status.values()),
        'closable_now': closable,
        'by_status': dict(sorted(by_status.items())),
        'open_by_route_mode': dict(sorted(by_mode.items())),
        'open_by_criterion': dict(sorted(by_criterion.items())),
        'chk_gates': measure(executions),
        'stagnant': closable == 0 and by_status.get('APROVADO', 0) == 0,
        'formal_closure': False,
    }


def module_certification(root):
    """Plan modules stay uncertified while individualization and the flag are open."""
    import json
    plan = json.loads((Path(root) / 'planning' / 'p.m.master-plan.plan.json').read_text(encoding='utf-8'))
    rows = []
    for row in plan['identifier_reconciliation']['links']['module']:
        blockers = []
        if row.get('certified') is not True:
            blockers.append('CERTIFIED_FLAG_FALSE')
        if row.get('individualization') != 'COMPLETE':
            blockers.append('INDIVIDUALIZATION_PENDING')
        if row.get('formal_closure') is True:
            blockers.append('UNEXPECTED_FORMAL_CLOSURE')
        refs = row.get('execution_refs') or []
        if row.get('owner') not in refs:
            blockers.append('OWNER_OUTSIDE_SCOPE')
        rows.append({'id': row['id'], 'owner': row.get('owner'), 'status': row.get('status'),
                     'individualization': row.get('individualization'), 'certified': False,
                     'blockers': blockers})
    return {'modules': rows, 'certified_count': sum(row['certified'] for row in rows),
            'pending_count': sum(bool(row['blockers']) for row in rows),
            'formal_closure': False}


def operational_integration(root, head):
    """Hash the kernel interfaces. A matching byte is not a qualified integration."""
    from tools.program.program_run import kernel_integration_inventory
    inventory = kernel_integration_inventory(Path(root))
    mismatches = []
    for row in inventory['interfaces']:
        fresh = fingerprint_file(Path(root) / row['path'])
        if fresh != row['sha256'] or row.get('interface_verified') is True:
            mismatches.append(row['path'])
    return {
        'source_commit': head,
        'status': inventory['status'],
        'interfaces': len(inventory['interfaces']),
        'counts': inventory['counts'],
        'bytes_match_tree': not mismatches,
        'interface_verified': sum(row.get('interface_verified') is True for row in inventory['interfaces']),
        'publication': 'DISABLED',
        'mismatches': mismatches,
        'blockers': ['SEMANTIC_INTERFACE_QUALIFICATION', 'PUBLICATION_DISABLED'],
        'formal_closure': False,
        'canonical_writeback': False,
    }


def build_pending_gates(root, head):
    root = Path(root)
    if _head(root) != head:
        raise ValueError('PENDING_GATES_HEAD_MISMATCH')
    criteria = criterion_closure(root)
    modules = module_certification(root)
    integration = operational_integration(root, head)
    return {
        'source_commit': head,
        'criterion_closure': criteria,
        'module_certification': modules,
        'operational_integration': integration,
        'formal_closure': False,
        'certified': False,
        'canonical_writeback': False,
        'publication_authorized': False,
    }
