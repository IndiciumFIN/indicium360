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
