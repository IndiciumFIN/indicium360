"""Find identifiers that are not bound to an existing EXEC. Never creates one."""


def propose(master, known):
    proposals = []

    def consider(namespace, row):
        refs = row.get('execution_refs') or []
        owner = row.get('owner')
        if owner not in known or any(ref not in known for ref in refs):
            proposals.append({'namespace': namespace, 'id': row.get('id'),
                              'owner': owner, 'reason': 'UNBOUND',
                              'creates_execution': False})

    for row in master.get('activities', []):
        consider('FRONT', row)
    links = (master.get('identifier_reconciliation') or {}).get('links', {})
    for namespace, rows in sorted(links.items()):
        for row in rows:
            consider(namespace, row)
    return proposals
