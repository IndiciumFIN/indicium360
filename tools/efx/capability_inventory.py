"""Candidate capability catalog of the whole tree. Reports only; never deletes or certifies."""
import argparse
import ast
import hashlib
import json
import re
import subprocess
from collections import Counter, defaultdict
from pathlib import Path

LANGUAGES = {'.py': 'python', '.js': 'javascript', '.mjs': 'javascript', '.cjs': 'javascript',
             '.ts': 'typescript', '.rb': 'ruby', '.sh': 'shell', '.bash': 'shell', '.ps1': 'powershell'}
# Non-Python extraction is textual: names only, without call analysis.
PATTERNS = {
    'javascript': r'^\s*(?:export\s+)?(?:default\s+)?(?:async\s+)?(?:function\*?\s+([\w$]+)|class\s+([\w$]+)|(?:const|let)\s+([\w$]+)\s*=\s*(?:async\s*)?(?:\([^)]*\)|[\w$]+)\s*=>)',
    'ruby': r'^\s*(?:def\s+([\w.?!]+)|class\s+([\w:]+)|module\s+([\w:]+))',
    'shell': r'^\s*(?:function\s+([\w-]+)|([\w-]+)\s*\(\)\s*\{)',
    'powershell': r'^\s*(?:function|filter)\s+([\w-]+)',
}
PATTERNS['typescript'] = PATTERNS['javascript']
EXEC_ID = re.compile(r'EXEC[-_](\d{6})')


def tracked(root):
    try:
        raw = subprocess.check_output(['git', 'ls-files', '-z'], cwd=root, stderr=subprocess.DEVNULL)
        return sorted(p for p in raw.decode('utf-8', 'surrogateescape').split('\0') if p)
    except (OSError, subprocess.CalledProcessError):
        return sorted(p.relative_to(root).as_posix() for p in root.rglob('*')
                      if p.is_file() and '.git' not in p.parts)


def dotted(path):
    name = path[:-3].replace('/', '.')
    return name[:-9] if name.endswith('.__init__') else name


def imports_of(tree, path):
    """Dotted names a module imports, including `from pkg import submodule` and relative forms."""
    package = path[:-3].split('/')[:-1]
    found = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            found.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            base = package[:len(package) - node.level + 1] if node.level else []
            module = '.'.join(base + (node.module.split('.') if node.module else []))
            found.add(module)
            found.update(f'{module}.{alias.name}'.lstrip('.') for alias in node.names)
        elif (isinstance(node, ast.Call) and node.args and isinstance(node.args[0], ast.Constant)
                and isinstance(node.args[0].value, str)
                and getattr(node.func, 'attr', getattr(node.func, 'id', '')) == 'import_module'):
            found.add(node.args[0].value)
    # Sibling imports of scripts run from their own directory.
    found.update('.'.join(package + [name]) for name in list(found) if package)
    return found


def python_records(path, tree):
    records = []

    def visit(node, prefix):
        for child in ast.iter_child_nodes(node):
            if not isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                visit(child, prefix)
                continue
            name = prefix + child.name
            body = child.body[1:] if ast.get_docstring(child) else child.body
            shape = ''.join(ast.dump(item) for item in body)
            args = '' if isinstance(child, ast.ClassDef) else ast.dump(child.args)
            records.append({
                'path': path, 'name': name, 'line': child.lineno, 'language': 'python',
                # Code objects of decorated functions start at the first decorator.
                'first_line': min([child.lineno] + [d.lineno for d in child.decorator_list]),
                'kind': 'class' if isinstance(child, ast.ClassDef) else 'function',
                'declared_purpose': (ast.get_docstring(child) or '').strip().split('\n')[0],
                'calls': sorted({getattr(c.func, 'attr', getattr(c.func, 'id', None))
                                 for c in ast.walk(child) if isinstance(c, ast.Call)} - {None}),
                # Trivial bodies are not evidence of duplication.
                'body_digest': hashlib.sha256((args + shape).encode()).hexdigest() if len(shape) > 200 else None})
            visit(child, name + '.')
    visit(tree, '')
    return records


def census(root):
    root = Path(root)
    paths = tracked(root)
    sources = {p: LANGUAGES[Path(p).suffix.lower()] for p in paths
               if Path(p).suffix.lower() in LANGUAGES and (root / p).is_file()}
    workflows = [p for p in paths if p.startswith('.github/workflows/') and p.endswith(('.yml', '.yaml'))]
    workflow = '\n'.join((root / p).read_text(encoding='utf-8', errors='replace') for p in workflows)
    records, modules, imports, errors, referenced, scripts = [], [], {}, [], defaultdict(set), set()
    names = Counter()
    for path, language in sources.items():
        text = (root / path).read_text(encoding='utf-8', errors='replace')
        modules.append(path)
        execs = sorted({'EXEC-' + n for n in EXEC_ID.findall(text)})
        if language == 'python':
            try:
                tree = ast.parse(text)
            except (SyntaxError, ValueError) as error:
                errors.append({'path': path, 'error': type(error).__name__, 'line': getattr(error, 'lineno', None)})
                continue
            imports[path] = imports_of(tree, path)
            for node in ast.walk(tree):
                if isinstance(node, ast.Name):
                    names[node.id] += 1
                elif isinstance(node, ast.Attribute):
                    names[node.attr] += 1
                elif isinstance(node, ast.Constant) and isinstance(node.value, str):
                    names[node.value] += 1
            if re.search(r'''__name__\s*==\s*['"]__main__['"]''', text):
                scripts.add(path)
            found = python_records(path, tree)
        else:
            found = []
            for number, line in enumerate(text.splitlines(), 1):
                match = re.match(PATTERNS[language], line)
                if match:
                    name = next(g for g in match.groups() if g)
                    found.append({'path': path, 'name': name, 'line': number, 'language': language,
                                  'kind': 'declaration', 'declared_purpose': '', 'calls': [], 'body_digest': None})
        for record in found:
            record['exec_mentions'] = execs
        records.extend(found)

    by_module = {dotted(p): p for p in sources if p.endswith('.py')}
    for path, wanted in imports.items():
        for name in wanted:
            target = by_module.get(name)
            if target and target != path:
                referenced[target].add(path)

    suites = re.findall(r'for suite in ([^;\n]+);', workflow)
    suites = {s for group in suites for s in group.split()}
    suites |= set(re.findall(r'discover\s+-s\s+([\w./-]+)', workflow))
    invoked = {by_module.get(m) or by_module.get(m + '.__main__') for m in re.findall(r'-m\s+([A-Za-z_][\w.]*)', workflow)}
    # Importing `from pkg.module import x` inside workflow heredocs also reaches it.
    invoked |= {by_module.get(m) for m in re.findall(r'^\s*from\s+([\w.]+)\s+import', workflow, re.M)}
    entry = {p for p in modules if p in workflow or p in invoked
             or (Path(p).name.startswith('test_') and str(Path(p).parent) in suites)}
    reached, queue = set(entry), list(entry)
    while queue:
        current = queue.pop()
        for name in imports.get(current, ()):
            target = by_module.get(name)
            if target and target not in reached:
                reached.add(target)
                queue.append(target)
    entrypoints = entry | {p for p in modules if p in scripts or Path(p).name.startswith('test_')
                           or Path(p).name == '__main__.py'}
    unused = sorted(p for p in modules if p.endswith('.py') and p not in referenced
                    and p not in entrypoints and not p.endswith('__init__.py'))
    digests = defaultdict(list)
    for record in records:
        leaf = record['name'].rsplit('.', 1)[-1]
        record['reachable_from_ci'] = record['path'] in reached  # static, not executed
        record['name_referenced'] = (None if record['language'] != 'python' else
                                     bool(names[leaf]) or leaf.startswith(('test', '__', 'exec_')))
        if record['body_digest']:
            digests[record['body_digest']].append(f"{record['path']}:{record['name']}")
    duplicates = sorted(sorted(group) for group in digests.values() if len(group) > 1)
    functions = [r for r in records if r['kind'] == 'function']
    return {'functions': len(functions), 'classes': sum(r['kind'] == 'class' for r in records),
            'modules': len(modules), 'entrypoints': len(entrypoints),
            'declarations_other_languages': sum(r['kind'] == 'declaration' for r in records),
            'languages': dict(sorted(Counter(sources.values()).items())),
            'unused': len(unused), 'unused_paths': unused,
            'not_reachable_from_ci_paths': sorted(p for p in modules if p not in reached and not p.endswith('__init__.py')),
            'unreferenced_functions': sorted(f"{r['path']}:{r['name']}" for r in records if r['name_referenced'] is False),
            'duplicate_bodies': duplicates, 'parse_errors': errors,
            'dependencies': {p: sorted(by_module[n] for n in w if n in by_module and by_module[n] != p)
                             for p, w in sorted(imports.items())},
            'records': records, 'analysis': 'STATIC_NOT_SEMANTIC',
            'deletion_authorized': False, 'certified': False, 'formal_closure': False}


def branch_only_sources(root, base='HEAD'):
    """Source blobs present on remote branches and absent from `base`: reuse candidates."""
    def git(*args):
        return subprocess.check_output(['git', *args], cwd=root, text=True, errors='surrogateescape')

    def blobs(ref):
        for row in filter(None, git('ls-tree', '-r', '-z', ref).split('\0')):
            meta, path = row.split('\t', 1)
            if Path(path).suffix.lower() in LANGUAGES:
                yield meta.split()[2], path
    present = {oid for oid, _ in blobs(base)}
    # Blobs that base already held at some commit are earlier versions, not new work.
    history = {oid for line in git('log', '--format=', '--raw', '--no-abbrev', '-m', base).splitlines()
               if line.startswith(':') for oid in line.split()[2:4]}
    shallow = git('rev-parse', '--is-shallow-repository').strip() == 'true'
    found = defaultdict(set)
    for ref in git('for-each-ref', '--format=%(refname)', 'refs/remotes').split():
        if not ref.endswith('/HEAD'):
            for oid, path in blobs(ref):
                if oid not in present:
                    found[(path, oid)].add(ref.removeprefix('refs/remotes/'))
    return [{'path': path, 'blob_sha': oid, 'branches': sorted(refs),
             'history': 'IN_BASE_HISTORY' if oid in history else 'UNKNOWN_SHALLOW' if shallow else 'NOT_IN_BASE_HISTORY',
             'disposition': 'SUPERSEDED_CANDIDATE' if oid in history else 'REVIEW_REQUIRED'}
            for (path, oid), refs in sorted(found.items())]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', default='.')
    parser.add_argument('--output', required=True)
    parser.add_argument('--branches', action='store_true')
    args = parser.parse_args(argv)
    result = census(args.root)
    if args.branches:
        result['branch_only_sources'] = branch_only_sources(args.root)
    Path(args.output).write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({k: (len(v) if isinstance(v, (list, dict)) and k != 'languages' else v)
                      for k, v in result.items()}, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
