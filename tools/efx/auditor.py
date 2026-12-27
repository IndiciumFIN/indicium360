"""Read-only review of executor results. This module does not commit or publish."""


def review(results):
    problems = []
    for row in results:
        if not isinstance(row, dict) or 'ok' not in row:
            problems.append('MISSING_RESULT')
        elif row.get('formal_closure') or row.get('canonical_writeback'):
            problems.append(row.get('name', 'UNNAMED'))
    return {'independent': True, 'problems': problems,
            'formal_closure': False, 'canonical_writeback': False}
