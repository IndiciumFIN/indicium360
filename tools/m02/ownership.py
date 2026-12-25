"""M02: candidate ownership by path, using the six codes of the EFX dependency map."""
EXCLUSIVE = ('efx/', 'efx-audit-catalog/')
SHARED = ('registers/', 'planning/', 'audit/', 'governance/', 'validators/', 'tests/', 'tools/', '.github/')


def classify_path(path, branch):
    if path.startswith(EXCLUSIVE) or path in ('EFX-AUDIT-SNAPSHOT.json',):
        return 'EFX_EXCLUSIVE'
    if path.startswith(SHARED):
        return 'EFX_SHARED'
    # Branch "efx" keeps the product at its root, before the move to efx/.
    if branch == 'efx' or branch.startswith(('auto/efx/', 'plano/efx-')):
        return 'HISTORICAL'
    return 'UNCLASSIFIED'
