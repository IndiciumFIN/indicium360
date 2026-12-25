"""Candidate dependency fingerprints; missing inputs fail closed."""
import hashlib
import json
import re

def fingerprint(stage, dependencies):
    if not isinstance(stage, str) or not stage or not isinstance(dependencies, dict) or not dependencies:
        raise ValueError("MISSING_DEPENDENCIES")
    for name, digest in dependencies.items():
        if not isinstance(name, str) or not name or not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest):
            raise ValueError("INVALID_DEPENDENCY")
    payload = json.dumps({"profile":"efx-stage-v1","stage":stage,"dependencies":dependencies}, sort_keys=True, separators=(",",":"), ensure_ascii=True)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()

def digest_bytes(content):
    return hashlib.sha256(content).hexdigest()


def fingerprint_file(path):
    """Hash an explicit regular file; never follow symbolic links."""
    from pathlib import Path
    path = Path(path)
    if path.is_symlink() or not path.is_file():
        raise ValueError("INVALID_FILE")
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def detect_changes(old, new):
    """Compare explicit SHA-256 manifests deterministically."""
    for manifest in (old, new):
        if not isinstance(manifest, dict):
            raise ValueError("INVALID_MANIFEST")
        for name, digest in manifest.items():
            if not isinstance(name, str) or not name or not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest):
                raise ValueError("INVALID_DEPENDENCY")
    return {
        "added": sorted(new.keys() - old.keys()),
        "removed": sorted(old.keys() - new.keys()),
        "modified": sorted(k for k in old.keys() & new.keys() if old[k] != new[k]),
    }


def transitive_fingerprints(graph, digests):
    """Resolve explicit dependency edges; reject cycles and missing nodes."""
    detect_changes({}, digests)
    if not isinstance(graph, dict) or set(graph) != set(digests):
        raise ValueError("INCOMPLETE_DEPENDENCY_GRAPH")
    for node, edges in graph.items():
        if not isinstance(edges, (list, tuple)) or any(not isinstance(edge, str) or edge not in graph for edge in edges):
            raise ValueError("UNKNOWN_DEPENDENCY:" + node)
        if len(edges) != len(set(edges)):
            raise ValueError("DUPLICATE_DEPENDENCY:" + node)
    resolved = {}
    remaining = set(graph)
    while remaining:
        ready = sorted(node for node in remaining if all(edge in resolved for edge in graph[node]))
        if not ready:
            raise ValueError("DEPENDENCY_CYCLE")
        for node in ready:
            inputs = {"self": digests[node]}
            inputs.update({"dependency:" + edge: resolved[edge] for edge in graph[node]})
            resolved[node] = fingerprint(node, inputs)
            remaining.remove(node)
    return resolved
