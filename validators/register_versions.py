"""Resolve candidate register versions deterministically."""
import re
import json
from pathlib import Path

CANONICAL = {
    "artifact-work-status": "work-status/r.w.artifact-work-status.register.json",
    "execution-ledger": "execution/r.e.execution-ledger.register.json",
}

def latest(root, name):
    canonical = Path(root) / "registers" / CANONICAL[name] if name in CANONICAL else None
    if canonical is not None and canonical.exists():
        data = json.loads(canonical.read_text(encoding="utf-8"))
        version = data.get("version")
        if not isinstance(version, str) or not re.fullmatch(r"(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)", version):
            raise ValueError("INVALID_CANONICAL_VERSION:" + name)
        legacy = [tuple(map(int, m.groups())) for p in (Path(root) / 'registers').iterdir() if p.is_file() and (m := re.fullmatch(re.escape(name) + r'\.v(\d+)\.(\d+)\.(\d+)\.json', p.name))]
        if legacy and tuple(map(int, version.split('.'))) < max(legacy):
            raise ValueError('STALE_CANONICAL_VERSION:' + name)
        return canonical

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
