"""Gera ou confere o inventário do conteúdo rastreado, exceto o próprio manifesto."""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FILE = 'gestao/inventario.json'
ROOTS = {'platform','products','support','00-meta','00-policies','00-masterdata','gestao',
         'homologacao','tools','docs','archive','tests','referencias','.github'}
ERROR = b'Input buffer contains unsupported ' + b'image format'


def check(condition, message):
    if not condition:
        raise ValueError(message)


def inventory():
    paths = subprocess.check_output(['git','ls-files','-z'],cwd=ROOT).decode().split('\0')
    items = {}
    for name in sorted(filter(None,paths)):
        if name == FILE:
            continue
        p = ROOT / name
        check(not p.is_symlink() and p.is_file(), name)
        check(name in {'README.md','PLANO.md'} or ('/' in name and name.split('/')[0] in ROOTS), name)
        check('00.template' not in name.lower().split('/'), name)
        check(p.suffix.lower() not in {'.xls','.xlsm','.xlsx','.xlsb','.ods','.env','.pem','.key'}, name)
        data = p.read_bytes()
        check((ERROR in data) == name.startswith('archive/erro-500/'), name)
        items[name] = hashlib.sha256(data).hexdigest()
    return items


if __name__ == '__main__':
    items = inventory()
    if sys.argv[1:] == ['--gerar']:
        (ROOT/FILE).write_text(json.dumps(items,indent=2,ensure_ascii=False)+'\n', encoding='utf8')
    else:
        check(items == json.loads((ROOT/FILE).read_text(encoding='utf8')), 'Inventário divergente')
    print(len(items), 'arquivos além do manifesto')
