"""Resolve candidate register versions deterministically."""
import re
import json
from pathlib import Path

CANONICAL = {
    "artifact-work-status": "work-status/r.w.artifact-work-status.register.json",
    "execution-ledger": "execution/r.e.execution-ledger.register.json",
}

def _read(path, base, name):
    if path.is_symlink() or not path.resolve().is_relative_to(base) or not path.is_file():
        raise ValueError("INVALID_REGISTER_PATH:" + name)
    def unique(pairs):
        result = {}
        for k, v in pairs:
            if k in result:
                raise ValueError("DUPLICATE_JSON_KEY:" + k)
            result[k] = v
        return result
    data = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique)
    if not isinstance(data, dict):
        raise ValueError("INVALID_REGISTER_OBJECT:" + name)
    return data

def latest(root, name):
    if not isinstance(name, str) or not re.fullmatch(r"[a-zA-Z0-9_-]+", name):
        raise ValueError("INVALID_REGISTER_NAME")
    directory = Path(root) / "registers"
    if directory.is_symlink():
        raise ValueError("INVALID_REGISTER_PATH:" + name)
    if not directory.is_dir():
        raise ValueError("REGISTER_NOT_FOUND:" + name)
    base = directory.resolve()

    pattern = re.compile(re.escape(name) + r"\.v(\d+)\.(\d+)\.(\d+)\.json")
    candidates = []
    for path in directory.iterdir():
        match = pattern.fullmatch(path.name)
        if match:
            version = tuple(map(int, match.groups()))
            if any(str(n) != raw for n, raw in zip(version, match.groups())):
                raise ValueError("INVALID_LEGACY_VERSION:" + name)
            candidates.append((version, path))
    versions = [v for v, _ in candidates]
    if len(versions) != len(set(versions)):
        raise ValueError("AMBIGUOUS_VERSION:" + name)
    for version, path in candidates:
        data = _read(path, base, name)
        if "version" in data and data["version"] != ".".join(map(str, version)):
            raise ValueError("LEGACY_VERSION_MISMATCH:" + name)

    canonical = directory / CANONICAL[name] if name in CANONICAL else None
    if canonical is not None:
        for parent in canonical.parents:
            if parent == directory:
                break
            if parent.is_symlink():
                raise ValueError("INVALID_REGISTER_PATH:" + name)
        if canonical.exists() or canonical.is_symlink():
            data = _read(canonical, base, name)
            version = data.get("version")
            if not isinstance(version, str) or not re.fullmatch(r"(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)", version):
                raise ValueError("INVALID_CANONICAL_VERSION:" + name)
            if versions and tuple(map(int, version.split("."))) < max(versions):
                raise ValueError("STALE_CANONICAL_VERSION:" + name)
            return canonical
    if not candidates:
        raise ValueError("REGISTER_NOT_FOUND:" + name)
    return max(candidates)[1]
