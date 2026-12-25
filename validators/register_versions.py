"""Resolve candidate register versions deterministically."""
import re
from pathlib import Path

def latest(root, name):
    pattern = re.compile(re.escape(name) + r"\.v(\d+)\.(\d+)\.(\d+)\.json")
    candidates = []
    for path in (Path(root) / "registers").iterdir():
        match = pattern.fullmatch(path.name)
        if match and path.is_file():
            candidates.append((tuple(map(int, match.groups())), path))
    if not candidates:
        raise ValueError("REGISTER_NOT_FOUND:" + name)
    versions = [v for v, _ in candidates]
    if len(versions) != len(set(versions)):
        raise ValueError("AMBIGUOUS_VERSION:" + name)
    return max(candidates)[1]
