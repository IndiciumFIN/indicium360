"""Generates test definitions only. Never overwrites observations."""
from catalog import ROOT, read
import json

for gate, profiles in [('G3',['E01','E02']),('G4',['E03','E04'])]:
    tests=[]
    for shortcut in read('products/shortcuts/shortcuts.json'):
        for profile in profiles:
            n=shortcut['id'][-3:]
            lang='pt-BR' if profile in ('E01','E03') else 'en-US'
            tests.append({'id':f'{gate}-{profile}-{n}','ambiente':profile,
                          'atalho':shortcut['id'],'documento':f'G1-{shortcut["id"]}-{lang}'})
    target=ROOT/f'gestao/registros/{gate.lower()}_casos.json'
    target.write_text(json.dumps(tests,ensure_ascii=False,indent=2)+'\n')
