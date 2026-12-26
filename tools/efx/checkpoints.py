"""Checkpoints that survive across CI runs, with transitive invalidation.

A result is reused only when the tracked tree, the executor code and the keys of
every declared dependency are unchanged and the stored result still matches its
own digest. Run identifiers are deliberately not part of the key.
"""
import hashlib
import json
from pathlib import Path


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def keys(base, dependencies):
    """Key per execution; a dependency key change changes every dependent key."""
    result, visiting = {}, set()

    def visit(eid):
        if eid in result:
            return result[eid]
        if eid in visiting:
            raise ValueError('DEPENDENCY_CYCLE:' + eid)
        visiting.add(eid)
        deps = [visit(d) for d in sorted(dependencies.get(eid, [])) if d in dependencies]
        visiting.discard(eid)
        result[eid] = digest([base, eid, deps])
        return result[eid]

    for eid in sorted(dependencies):
        visit(eid)
    return result


class Store:
    def __init__(self, folder):
        self.folder = Path(folder)
        self.folder.mkdir(parents=True, exist_ok=True)

    def get(self, eid, key):
        try:
            saved = json.loads((self.folder / (eid + '.json')).read_bytes())
            if saved['key'] == key and saved['sha256'] == digest(saved['result']):
                return saved['result']
        except (OSError, ValueError, KeyError, TypeError):
            pass
        return None

    def put(self, eid, key, result):
        target = self.folder / (eid + '.json')
        temp = target.with_suffix('.tmp')
        temp.write_text(json.dumps({'key': key, 'sha256': digest(result), 'result': result}, indent=2))
        temp.replace(target)
