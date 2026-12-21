"""Deterministic offline build. No remote APIs or user data."""
import base64
import hashlib
import json
from catalog import ROOT, archive, compile_catalog, load, read, indexed, require


def build():
    archive()
    examples=read('products/python/finance_python_core_catalog.v1.0.0.json')['items']
    require(len(indexed(examples,'canonical_id'))==38,'Python')
    python=[]
    for x in examples:
        module=x['python']['module']
        require(module.isidentifier(),module)
        python.append(dict(active=True,id=x['canonical_id'],category=module,
            title=x['title'],goal=x['summary'],code=x['python']['code_example'],
            aliases=x['search_intent']['keywords'],check=' '.join(x['assurance']['validation_checks']),
            source='https://docs.python.org/3/library/'+module+'.html'))
    lessons=read('products/learning/lessons.json')
    indexed(lessons)
    for x in lessons:
        require(x['source'].startswith(('https://support.microsoft.com/','https://learn.microsoft.com/')),x['id'])
    db=dict(excel=compile_catalog(load()),python=python,
        learning=[dict(x,category=x['group'],title=x['name'],active=True,aliases=[]) for x in lessons])
    output=ROOT/'dist'
    output.mkdir(exist_ok=True)
    payload=json.dumps(db,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')
    js=(ROOT/'products/shortcuts/engine.js').read_text()+'\nconst db='+payload+';\n'+(ROOT/'platform/app.js').read_text()
    digest=base64.b64encode(hashlib.sha256(js.encode()).digest()).decode()
    page=(ROOT/'platform/page.html').read_text().replace('@HASH@',digest).replace('@SCRIPT@',js)
    require(len(page.encode())<400000,'page budget')
    (output/'index.html').write_bytes(page.encode())
    (output/'search.json').write_text(json.dumps(db['excel'],ensure_ascii=False))
    print(json.dumps({k:len(v) for k,v in db.items()} | {'bytes':len(page.encode()),'sha256':hashlib.sha256(page.encode()).hexdigest()}))


if __name__=='__main__':
    build()
