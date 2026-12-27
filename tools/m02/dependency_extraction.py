"""M02-G06: derive dependency edges from pinned blobs. Static only; nothing is executed."""
import ast, base64, fnmatch, json, posixpath, re, shlex
from commit_divergence import git
from tree_inventory import inventory

LIMIT = 4 * 1024 * 1024
MARKDOWN = re.compile(r'\]\(([^)\s#?]+)')
WEB = re.compile(r'''(?:\bsrc|\bhref)\s*=\s*["']([^"'#?]+)|(?:\bfrom|\bimport|require\()\s*["'](\.{1,2}/[^"']+)["']''')
WORKFLOW = re.compile(r'(?:python3?(?:\s+-[A-Za-z]+)*|node|ruby|bash|sh)\s+([\w./-]+\.(?:py|cjs|js|rb|sh))')
MODULE = re.compile(r'python3?(?:\s+-[A-Za-z]+)*\s+-m\s+([A-Za-z_][\w.]*)')


def enc(path):
    return base64.b64encode(path.encode('utf-8', 'surrogateescape')).decode()


def literal_string(node):
    """Resolve only deterministic string expressions without executing source."""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        left, right = literal_string(node.left), literal_string(node.right)
        if left is not None and right is not None:
            return left + right
    if isinstance(node, ast.JoinedStr):
        parts = []
        for value in node.values:
            if isinstance(value, ast.FormattedValue):
                if value.conversion != -1 or value.format_spec is not None:
                    return None
                value = value.value
            part = literal_string(value)
            if part is None:
                return None
            parts.append(part)
        return ''.join(parts)
    return None


def python_refs(path, text, files):
    """Return (resolved, unresolved_local) for one Python source."""
    tree = ast.parse(text)
    here = posixpath.dirname(path)
    roots = [here]
    while here:
        here = posixpath.dirname(here)
        roots.append(here)
    names = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names += [(a.name, 0) for a in node.names]
        elif isinstance(node, ast.ImportFrom):
            base = node.module or ''
            for a in node.names:
                names.append((f'{base}.{a.name}' if base else a.name, node.level))
    found, missing = set(), set()
    # Discover imported aliases conservatively; never infer runtime variable values.
    aliases = {'import_module', '__import__'}
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module == 'importlib' and not node.level:
            aliases.update(a.asname or a.name for a in node.names if a.name == 'import_module')
    # Literal dynamic imports are discoverable; computed targets remain explicit gaps.
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        fn = node.func
        dynamic = (isinstance(fn, ast.Name) and fn.id in aliases
                   or isinstance(fn, ast.Attribute) and fn.attr == 'import_module')
        if not dynamic:
            continue
        name = literal_string(node.args[0]) if node.args else None
        if name is not None:
            if name.startswith('.'):
                missing.add('DYNAMIC_RELATIVE_IMPORT:' + name)
            else:
                names.append((name, 0))
        else:
            missing.add('DYNAMIC_IMPORT_TARGET:' + str(node.lineno))
    for name, level in names:
        parts = name.split('.')
        if level:
            start = posixpath.dirname(path)
            for _ in range(level - 1):
                start = posixpath.dirname(start)
            search = [start]
        else:
            search = roots
        hit = None
        # "from a import b" may name a symbol, so also try the parent module.
        for size in (len(parts), len(parts) - 1):
            if size <= 0 or hit:
                continue
            for root in search:
                stem = posixpath.join(root, *parts[:size])
                for candidate in (stem + '.py', stem + '/__init__.py'):
                    if candidate in files:
                        hit = candidate
                        break
                if hit:
                    break
        if hit:
            if hit != path:
                found.add(hit)
        elif level:
            missing.add('.' * level + name)
    return found, missing


def relative(path, ref, files):
    if '://' in ref or ref.startswith(('mailto:', 'data:', '/', '$', '{', '<')):
        return None, False
    target = posixpath.normpath(posixpath.join(posixpath.dirname(path), ref))
    if target in files:
        return target, False
    if any(f.startswith(target + '/') for f in files):
        return None, False
    return None, bool(posixpath.splitext(ref)[1])


def strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for item in value.values():
            yield from strings(item)
    elif isinstance(value, list):
        for item in value:
            yield from strings(item)


def workflow_commands(text, files):
    """Resolve literal commands and the bounded literal suite loop; never execute."""
    found, missing = set(), set()
    for ref in WORKFLOW.findall(text):
        target = posixpath.normpath(ref)
        if target in files:
            found.add(target)
        else:
            missing.add('COMMAND:' + ref)
    for module in MODULE.findall(text):
        stem = module.replace('.', '/')
        candidates = [stem + '.py', stem + '/__main__.py']
        hits = [p for p in candidates if p in files]
        found.update(hits)
        if not hits and module.startswith(('tools.', 'validators.', 'tests.')):
            missing.add('MODULE:' + module)
    for line in text.splitlines():
        if not re.search(r'\b-m\s+unittest\s+discover\b', line):
            continue
        try:
            args = shlex.split(line.split('unittest discover', 1)[1])
            directory = args[args.index('-s') + 1] if '-s' in args else '.'
            pattern = args[args.index('-p') + 1] if '-p' in args else 'test*.py'
        except (ValueError, IndexError):
            missing.add('TEST_DISCOVERY:' + line.strip())
            continue
        dirs = [directory]
        if directory.startswith('$'):
            variable = directory.lstrip('$').strip('{}')
            loops = re.findall(r'(?m)^\s*for\s+' + re.escape(variable) + r'\s+in\s+([\w./ -]+);\s*do\s*$', text)
            dirs = loops[0].split() if len(loops) == 1 else []
            if not dirs:
                missing.add('TEST_DISCOVERY:' + directory)
        for folder in dirs:
            prefix = posixpath.normpath(folder)
            prefix = '' if prefix == '.' else prefix + '/'
            hits = {p for p in files if p.startswith(prefix)
                    and fnmatch.fnmatchcase(posixpath.basename(p), pattern)}
            found.update(hits)
            if not hits:
                missing.add('TEST_DISCOVERY:' + folder)
    return found, missing


def extract(repo, commit):
    doc = inventory(repo, commit)
    files = {}
    for row in doc['entries']:
        if row['type'] == 'blob' and row['mode'] != '120000':
            files[base64.b64decode(row['path_b64']).decode('utf-8', 'surrogateescape')] = row
    edges, unresolved, skipped = set(), [], []
    for path, row in sorted(files.items()):
        suffix = posixpath.splitext(path)[1].lower()
        if suffix not in ('.py', '.json', '.md', '.html', '.js', '.cjs', '.mjs', '.jsx', '.yml', '.yaml'):
            continue
        if row['size'] > LIMIT:
            skipped.append([path, 'SIZE_LIMIT'])
            continue
        found, missing = set(), set()
        try:
            text = git(repo, 'cat-file', 'blob', row['sha'])[1].decode('utf-8-sig')
            if suffix == '.py':
                found, missing = python_refs(path, text, files)
            elif suffix == '.json':
                for value in strings(json.loads(text)):
                    ref = value.split('#')[0]
                    if ref in files and '/' in ref:
                        found.add(ref)
                    elif ref.startswith(('./', '../')):
                        hit, bad = relative(path, ref, files)
                        if hit:
                            found.add(hit)
                        elif bad:
                            missing.add(ref)
            elif suffix in ('.yml', '.yaml'):
                if path.startswith('.github/workflows/'):
                    for ref in re.findall(r'(?m)^\s*(?:-\s*)?uses:\s*["\']?(\./[^\s"\'#]+)', text):
                        target = posixpath.normpath(ref)
                        candidates = [target, target + '/action.yml', target + '/action.yaml']
                        hits = [candidate for candidate in candidates if candidate in files]
                        if hits:
                            found.update(hits)
                        else:
                            missing.add(ref)
                    commands, gaps = workflow_commands(text, files)
                    found.update(commands)
                    missing.update(gaps)
            else:
                pattern = MARKDOWN if suffix == '.md' else WEB
                for match in pattern.findall(text):
                    ref = match if isinstance(match, str) else match[0] or match[1]
                    hit, bad = relative(path, ref, files)
                    if hit:
                        found.add(hit)
                    elif bad:
                        missing.add(ref)
        except (UnicodeError, ValueError, SyntaxError, RecursionError):
            skipped.append([path, 'UNPARSEABLE'])
            continue
        edges.update((path, target) for target in found if target != path)
        unresolved += [[path, ref] for ref in sorted(missing)]
    declarations = [{'source': enc(a), 'target': enc(b)} for a, b in sorted(edges)]
    return {'commit': commit, 'edges': sorted(map(list, edges)), 'declarations': declarations,
            'unresolved': unresolved, 'skipped': skipped, 'coverage': 'STATIC_LITERAL_REFERENCES'}
):
            variable = directory.lstrip('
    doc = inventory(repo, commit)
    files = {}
    for row in doc['entries']:
        if row['type'] == 'blob' and row['mode'] != '120000':
            files[base64.b64decode(row['path_b64']).decode('utf-8', 'surrogateescape')] = row
    edges, unresolved, skipped = set(), [], []
    for path, row in sorted(files.items()):
        suffix = posixpath.splitext(path)[1].lower()
        if suffix not in ('.py', '.json', '.md', '.html', '.js', '.cjs', '.mjs', '.jsx', '.yml', '.yaml'):
            continue
        if row['size'] > LIMIT:
            skipped.append([path, 'SIZE_LIMIT'])
            continue
        found, missing = set(), set()
        try:
            text = git(repo, 'cat-file', 'blob', row['sha'])[1].decode('utf-8-sig')
            if suffix == '.py':
                found, missing = python_refs(path, text, files)
            elif suffix == '.json':
                for value in strings(json.loads(text)):
                    ref = value.split('#')[0]
                    if ref in files and '/' in ref:
                        found.add(ref)
                    elif ref.startswith(('./', '../')):
                        hit, bad = relative(path, ref, files)
                        if hit:
                            found.add(hit)
                        elif bad:
                            missing.add(ref)
            elif suffix in ('.yml', '.yaml'):
                if path.startswith('.github/workflows/'):
                    for ref in re.findall(r'(?m)^\s*(?:-\s*)?uses:\s*["\']?(\./[^\s"\'#]+)', text):
                        target = posixpath.normpath(ref)
                        candidates = [target, target + '/action.yml', target + '/action.yaml']
                        hits = [candidate for candidate in candidates if candidate in files]
                        if hits:
                            found.update(hits)
                        else:
                            missing.add(ref)
                    for ref in WORKFLOW.findall(text):
                        if ref in files:
                            found.add(ref)
                    for module in MODULE.findall(text):
                        ref = module.replace('.', '/') + '.py'
                        if ref in files:
                            found.add(ref)
            else:
                pattern = MARKDOWN if suffix == '.md' else WEB
                for match in pattern.findall(text):
                    ref = match if isinstance(match, str) else match[0] or match[1]
                    hit, bad = relative(path, ref, files)
                    if hit:
                        found.add(hit)
                    elif bad:
                        missing.add(ref)
        except (UnicodeError, ValueError, SyntaxError, RecursionError):
            skipped.append([path, 'UNPARSEABLE'])
            continue
        edges.update((path, target) for target in found if target != path)
        unresolved += [[path, ref] for ref in sorted(missing)]
    declarations = [{'source': enc(a), 'target': enc(b)} for a, b in sorted(edges)]
    return {'commit': commit, 'edges': sorted(map(list, edges)), 'declarations': declarations,
            'unresolved': unresolved, 'skipped': skipped, 'coverage': 'STATIC_LITERAL_REFERENCES'}
).strip('{}')
            loops = re.findall(r'(?m)^\s*for\s+' + re.escape(variable) + r'\s+in\s+([\w./ -]+);\s*do\s*
    doc = inventory(repo, commit)
    files = {}
    for row in doc['entries']:
        if row['type'] == 'blob' and row['mode'] != '120000':
            files[base64.b64decode(row['path_b64']).decode('utf-8', 'surrogateescape')] = row
    edges, unresolved, skipped = set(), [], []
    for path, row in sorted(files.items()):
        suffix = posixpath.splitext(path)[1].lower()
        if suffix not in ('.py', '.json', '.md', '.html', '.js', '.cjs', '.mjs', '.jsx', '.yml', '.yaml'):
            continue
        if row['size'] > LIMIT:
            skipped.append([path, 'SIZE_LIMIT'])
            continue
        found, missing = set(), set()
        try:
            text = git(repo, 'cat-file', 'blob', row['sha'])[1].decode('utf-8-sig')
            if suffix == '.py':
                found, missing = python_refs(path, text, files)
            elif suffix == '.json':
                for value in strings(json.loads(text)):
                    ref = value.split('#')[0]
                    if ref in files and '/' in ref:
                        found.add(ref)
                    elif ref.startswith(('./', '../')):
                        hit, bad = relative(path, ref, files)
                        if hit:
                            found.add(hit)
                        elif bad:
                            missing.add(ref)
            elif suffix in ('.yml', '.yaml'):
                if path.startswith('.github/workflows/'):
                    for ref in re.findall(r'(?m)^\s*(?:-\s*)?uses:\s*["\']?(\./[^\s"\'#]+)', text):
                        target = posixpath.normpath(ref)
                        candidates = [target, target + '/action.yml', target + '/action.yaml']
                        hits = [candidate for candidate in candidates if candidate in files]
                        if hits:
                            found.update(hits)
                        else:
                            missing.add(ref)
                    for ref in WORKFLOW.findall(text):
                        if ref in files:
                            found.add(ref)
                    for module in MODULE.findall(text):
                        ref = module.replace('.', '/') + '.py'
                        if ref in files:
                            found.add(ref)
            else:
                pattern = MARKDOWN if suffix == '.md' else WEB
                for match in pattern.findall(text):
                    ref = match if isinstance(match, str) else match[0] or match[1]
                    hit, bad = relative(path, ref, files)
                    if hit:
                        found.add(hit)
                    elif bad:
                        missing.add(ref)
        except (UnicodeError, ValueError, SyntaxError, RecursionError):
            skipped.append([path, 'UNPARSEABLE'])
            continue
        edges.update((path, target) for target in found if target != path)
        unresolved += [[path, ref] for ref in sorted(missing)]
    declarations = [{'source': enc(a), 'target': enc(b)} for a, b in sorted(edges)]
    return {'commit': commit, 'edges': sorted(map(list, edges)), 'declarations': declarations,
            'unresolved': unresolved, 'skipped': skipped, 'coverage': 'STATIC_LITERAL_REFERENCES'}
, text)
            dirs = loops[0].split() if len(loops) == 1 else []
            if not dirs:
                missing.add('TEST_DISCOVERY:' + directory)
        for folder in dirs:
            prefix = posixpath.normpath(folder)
            prefix = '' if prefix == '.' else prefix + '/'
            hits = {p for p in files if p.startswith(prefix)
                    and fnmatch.fnmatchcase(posixpath.basename(p), pattern)}
            found.update(hits)
            if not hits:
                missing.add('TEST_DISCOVERY:' + folder)
    return found, missing


def extract(repo, commit):
    doc = inventory(repo, commit)
    files = {}
    for row in doc['entries']:
        if row['type'] == 'blob' and row['mode'] != '120000':
            files[base64.b64decode(row['path_b64']).decode('utf-8', 'surrogateescape')] = row
    edges, unresolved, skipped = set(), [], []
    for path, row in sorted(files.items()):
        suffix = posixpath.splitext(path)[1].lower()
        if suffix not in ('.py', '.json', '.md', '.html', '.js', '.cjs', '.mjs', '.jsx', '.yml', '.yaml'):
            continue
        if row['size'] > LIMIT:
            skipped.append([path, 'SIZE_LIMIT'])
            continue
        found, missing = set(), set()
        try:
            text = git(repo, 'cat-file', 'blob', row['sha'])[1].decode('utf-8-sig')
            if suffix == '.py':
                found, missing = python_refs(path, text, files)
            elif suffix == '.json':
                for value in strings(json.loads(text)):
                    ref = value.split('#')[0]
                    if ref in files and '/' in ref:
                        found.add(ref)
                    elif ref.startswith(('./', '../')):
                        hit, bad = relative(path, ref, files)
                        if hit:
                            found.add(hit)
                        elif bad:
                            missing.add(ref)
            elif suffix in ('.yml', '.yaml'):
                if path.startswith('.github/workflows/'):
                    for ref in re.findall(r'(?m)^\s*(?:-\s*)?uses:\s*["\']?(\./[^\s"\'#]+)', text):
                        target = posixpath.normpath(ref)
                        candidates = [target, target + '/action.yml', target + '/action.yaml']
                        hits = [candidate for candidate in candidates if candidate in files]
                        if hits:
                            found.update(hits)
                        else:
                            missing.add(ref)
                    for ref in WORKFLOW.findall(text):
                        if ref in files:
                            found.add(ref)
                    for module in MODULE.findall(text):
                        ref = module.replace('.', '/') + '.py'
                        if ref in files:
                            found.add(ref)
            else:
                pattern = MARKDOWN if suffix == '.md' else WEB
                for match in pattern.findall(text):
                    ref = match if isinstance(match, str) else match[0] or match[1]
                    hit, bad = relative(path, ref, files)
                    if hit:
                        found.add(hit)
                    elif bad:
                        missing.add(ref)
        except (UnicodeError, ValueError, SyntaxError, RecursionError):
            skipped.append([path, 'UNPARSEABLE'])
            continue
        edges.update((path, target) for target in found if target != path)
        unresolved += [[path, ref] for ref in sorted(missing)]
    declarations = [{'source': enc(a), 'target': enc(b)} for a, b in sorted(edges)]
    return {'commit': commit, 'edges': sorted(map(list, edges)), 'declarations': declarations,
            'unresolved': unresolved, 'skipped': skipped, 'coverage': 'STATIC_LITERAL_REFERENCES'}
