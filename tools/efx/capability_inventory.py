"""Inventory functions and entry points. Unused code is reported, never deleted."""
import ast
import re
from pathlib import Path


def census(root):
    root = Path(root)
    functions, classes, modules = [], [], []
    imported, entrypoints = set(), set()
    workflow = '\n'.join(path.read_text(encoding='utf-8', errors='replace')
                         for path in (root / '.github' / 'workflows').glob('*.yml'))
    paths = sorted(root.glob('tools/**/*.py')) + sorted(root.glob('tests/**/*.py')) + sorted(root.glob('validators/**/*.py'))
    for path in paths:
        relative = path.relative_to(root).as_posix()
        modules.append(relative)
        if path.name.startswith('test_') or path.name == '__main__.py' or relative in workflow:
            entrypoints.add(relative)
        try:
            tree = ast.parse(path.read_text(encoding='utf-8'))
        except SyntaxError:
            continue
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                functions.append(relative + ':' + node.name)
            elif isinstance(node, ast.ClassDef):
                classes.append(relative + ':' + node.name)
            elif isinstance(node, ast.ImportFrom) and node.module:
                imported.add(node.module.replace('.', '/') + '.py')
            elif isinstance(node, ast.Import):
                imported.update(alias.name.replace('.', '/') + '.py' for alias in node.names)
    for module in re.findall(r'(?:^|\s)-m\s+([A-Za-z0-9_.]+)', workflow):
        entrypoints.add(module.replace('.', '/') + '.py')
        entrypoints.add(module.replace('.', '/') + '/__init__.py')
    unused = sorted(path for path in modules if path not in imported and path not in entrypoints and not path.endswith('__init__.py'))
    return {'functions': len(functions), 'classes': len(classes), 'modules': len(modules),
            'entrypoints': len(entrypoints), 'unused': len(unused), 'unused_paths': unused,
            'deletion_authorized': False, 'certified': False, 'formal_closure': False}
