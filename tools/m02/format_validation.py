"""M02-G05: specialised read-only validators (stdlib, node --check, bash -n). Nothing is executed."""
import ast, hashlib, io, json, posixpath, shutil, struct, subprocess, tempfile, zipfile, zlib
from html.parser import HTMLParser
from pathlib import Path
from artifact_audit import unique

MAX_BYTES = 8 * 1024 * 1024
MAX_EXPANDED = 64 * 1024 * 1024
TEXT = ('.md', '.txt', '.css', '.csv', '.yml', '.yaml', '.sql', '.jsx', '.ts', '.svg')


def constant(value):
    raise ValueError('NONFINITE_JSON')


def syntax_tool(command, suffix, raw):
    if not shutil.which(command[0]):
        return 'HOLD_TOOL_UNAVAILABLE'
    with tempfile.TemporaryDirectory() as tmp:
        target = Path(tmp) / ('candidate' + suffix)
        target.write_bytes(raw)
        done = subprocess.run([*command, str(target)], capture_output=True, timeout=30, cwd=tmp,
                              env={'PATH': '/usr/local/bin:/usr/bin:/bin'})
    return 'PASS' if done.returncode == 0 else 'FAIL'


def png(raw):
    if raw[:8] != b'\x89PNG\r\n\x1a\n':
        return 'FAIL'
    offset = 8
    while offset + 12 <= len(raw):
        size = struct.unpack('>I', raw[offset:offset + 4])[0]
        chunk = raw[offset + 4:offset + 8 + size]
        stored = raw[offset + 8 + size:offset + 12 + size]
        if len(chunk) != size + 4 or len(stored) != 4 or struct.unpack('>I', stored)[0] != zlib.crc32(chunk):
            return 'FAIL'
        if chunk[:4] == b'IEND':
            return 'PASS'
        offset += 12 + size
    return 'FAIL'


def archive(raw):
    try:
        with zipfile.ZipFile(io.BytesIO(raw)) as handle:
            infos = handle.infolist()
            if sum(i.file_size for i in infos) > MAX_EXPANDED:
                return 'HOLD_SIZE_LIMIT'
            if any(i.filename.startswith('/') or '..' in i.filename.split('/') for i in infos):
                return 'FAIL'
            return 'PASS' if handle.testzip() is None else 'FAIL'
    except (zipfile.BadZipFile, zlib.error, RuntimeError, NotImplementedError):
        return 'FAIL'


def validate(path, raw):
    """Return PASS, FAIL or HOLD_* for syntax/structure only (never functional approval)."""
    if len(raw) > MAX_BYTES:
        return 'HOLD_SIZE_LIMIT'
    if raw.startswith(b'version https://git-lfs.github.com/spec/v1\n'):
        return 'HOLD_LFS_CONTENT'
    suffix = posixpath.splitext(path)[1].lower()
    try:
        if suffix == '.json':
            json.loads(raw.decode('utf-8-sig'), object_pairs_hook=unique, parse_constant=constant)
        elif suffix == '.py':
            ast.parse(raw.decode('utf-8-sig'))
        elif suffix in ('.js', '.cjs', '.mjs'):
            return syntax_tool(['node', '--check'], suffix, raw)
        elif suffix == '.sh':
            return syntax_tool(['bash', '-n'], suffix, raw)
        elif suffix in ('.html', '.htm'):
            parser = HTMLParser()
            parser.feed(raw.decode('utf-8-sig'))
            parser.close()
        elif suffix == '.png':
            return png(raw)
        elif suffix in ('.jpg', '.jpeg'):
            return 'PASS' if raw[:2] == b'\xff\xd8' and raw.rstrip(b'\0')[-2:] == b'\xff\xd9' else 'FAIL'
        elif suffix == '.zip':
            return archive(raw)
        elif suffix in TEXT:
            raw.decode('utf-8-sig')
            return 'HOLD_ENCODING_ONLY'
        else:
            return 'HOLD_UNSUPPORTED_FORMAT'
    except (UnicodeError, ValueError, SyntaxError, RecursionError):
        return 'FAIL'
    return 'PASS'


def manifest(entries, read):
    """Verify every SHA256SUMS found. entries: {path: row}; read(path) -> bytes."""
    results = []
    for name in sorted(p for p in entries if posixpath.basename(p) == 'SHA256SUMS'):
        base = posixpath.dirname(name)
        listed, bad, covered = 0, [], set()
        for line in read(name).decode('utf-8', 'replace').splitlines():
            if not line.strip():
                continue
            expected, _, ref = line.partition(' ')
            target = posixpath.normpath(posixpath.join(base, ref.strip().lstrip('*')))
            listed += 1
            if target not in entries or hashlib.sha256(read(target)).hexdigest() != expected:
                bad.append(target)
            else:
                covered.add(target)
        under = [p for p in entries if p != name and (not base or p.startswith(base + '/'))]
        bad.extend(p for p in under if p not in covered and p not in bad)
        results.append({'manifest': name, 'listed': listed, 'files_in_scope': len(under),
                        'mismatches': bad, 'status': 'FAIL' if bad else 'PASS'})
    return results
