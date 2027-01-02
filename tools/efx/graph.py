"""Pure graph primitives shared by EFX orchestration and readiness checks."""


def index(rows, key='id'):
    result = {row[key]: row for row in rows}
    if len(result) != len(rows):
        raise ValueError('DUPLICATE_ID')
    return result


def waves(rows):
    """Return deterministic topological waves or reject a dependency cycle."""
    graph = index(rows)
    todo = set(graph)
    result = []
    while todo:
        ready = sorted(k for k in todo if not todo.intersection(graph[k]['dependencies']))
        if not ready:
            raise ValueError('DEPENDENCY_CYCLE')
        result.append(ready)
        todo.difference_update(ready)
    return result
