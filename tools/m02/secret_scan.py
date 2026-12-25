"""M02 I08: credential patterns over every blob reachable from the snapshot. Values are never printed."""
import re
import subprocess
from commit_divergence import git

PATTERNS = {
    'GITHUB_TOKEN': rb'gh[pousr]_[A-Za-z0-9]{36,}|github_pat_[A-Za-z0-9_]{60,}',
    'AWS_ACCESS_KEY': rb'\bAKIA[0-9A-Z]{16}\b',
    'PRIVATE_KEY': rb'-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----\s+[A-Za-z0-9+/]{40}',
    'API_SECRET_KEY': rb'\bsk-(?:ant-|proj-)?[A-Za-z0-9_-]{40,}',
    'SERVICE_JWT': rb'eyJ[A-Za-z0-9_-]{20,}\.eyJ[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{20,}',
}
COMPILED = {name: re.compile(value) for name, value in PATTERNS.items()}


def scan_bytes(raw):
    return sorted(name for name, pattern in COMPILED.items() if pattern.search(raw))


def scan(repo, max_bytes=8 * 1024 * 1024):
    listing = git(repo, 'cat-file', '--batch-all-objects', '--batch-check')[1].decode()
    blobs = [(o, int(s)) for o, kind, s in (l.split() for l in listing.splitlines()) if kind == 'blob']
    findings, skipped = [], []
    wanted = [o for o, size in blobs if size <= max_bytes]
    skipped = [o for o, size in blobs if size > max_bytes]
    out = subprocess.run(['git', '-C', str(repo), 'cat-file', '--batch'], input=('\n'.join(wanted) + '\n').encode(),
                         capture_output=True, check=True, timeout=300).stdout if wanted else b''
    offset = 0
    for _ in wanted:
        end = out.index(b'\n', offset)
        oid, _, size = out[offset:end].split()
        raw = out[end + 1:end + 1 + int(size)]
        offset = end + 2 + int(size)
        hits = scan_bytes(raw)
        if hits:
            findings.append({'blob_sha': oid.decode(), 'patterns': hits})
    return {'blobs_scanned': len(wanted), 'skipped_over_limit': skipped, 'findings': findings}
