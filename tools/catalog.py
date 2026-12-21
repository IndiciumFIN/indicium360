"""Efetuar Excel — compilation of public, offline projections."""
import json, hashlib, zipfile
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def read(path):
    return json.loads((ROOT / path).read_text(encoding="utf8"))


def indexed(rows, key="id"):
    table = {row[key]: row for row in rows}
    require(len(rows) == len(table) and all(table), key)
    return table


def archive():
    entries = read("archive/origem.json")
    require(len(entries) == 10 and sum(len(e['aliases']) for e in entries.values()) == 3, 'archive')
    for digest, entry in entries.items():
        path = ROOT / entry['path']
        require(hashlib.sha256(path.read_bytes()).hexdigest() == digest, path)
        if path.suffix == '.zip':
            with zipfile.ZipFile(path) as file:
                require(file.testzip() is None and len(file.namelist()) == len(set(file.namelist())), path)
                if 'manifest-sha256.json' in file.namelist():
                    files = json.loads(file.read('manifest-sha256.json'))['files']
                    actual = {n for n in file.namelist() if not n.endswith('/')} - {'manifest-sha256.json'}
                    require(len(files) == len(actual) == 391 and actual == {x['path'] for x in files}, path)
                    for obj in files:
                        require(hashlib.sha256(file.read(obj['path'])).hexdigest() == obj['sha256'], obj['path'])


def load():
    return {p.stem: read(p) for p in (ROOT/'products/shortcuts').glob('*.json')}


def compile_catalog(data):
    tables = {name:indexed(rows) for name,rows in data.items()}
    actions, keys = tables['actions'], tables['key_sequences']
    evidence, sources = tables['evidence'], tables['sources']
    binds = indexed(data['bindings'],'shortcut_ref')
    variants = indexed(data['localized_variants'],'original_shortcut_ref')
    risks = read('gestao/registros/riscos.json')
    shortcuts = tables['shortcuts']
    require(len(actions)==len(shortcuts)==len(binds)==len(evidence)==73, 'coverage')
    require(set(shortcuts)==set(binds) and set(variants)<=set(shortcuts), 'bindings')
    require(len(variants)==5 and len(keys)==74 and len(sources)==2, 'sources')
    require({x['action_ref'] for x in shortcuts.values()}==set(actions), 'actions')
    require({x['evidence_ref'] for x in binds.values()}==set(evidence), 'evidence')
    for source in sources.values():
        u=urlsplit(source['url'])
        require(u.scheme=='https' and u.netloc=='support.microsoft.com', 'source')
    review=read('gestao/revisao-r4.json')
    us={x['keys_display'] for x in shortcuts.values()}
    extra={x['keys_display'] for x in variants.values()}-us
    require(len(us)==72 and extra=={'Ctrl+N','Ctrl+Alt+T'} and
            us|extra=={x['keys_display'] for x in keys.values()},'Sequências distintas')
    output=[]
    for sid,x in shortcuts.items():
        b=binds[sid]
        action=actions[x['action_ref']]
        key=keys[b['key_sequence_ref']]
        ev=evidence[b['evidence_ref']]
        require(b['action_ref']==action['id']==x['relationships']['performs'],sid)
        require(sid in action['relationships']['performed_by'],sid)
        require(key['keys_display']==x['keys_display'] and b['id']==ev['binding_ref'],sid)
        require(ev['source_ref'] in b['source_refs'] and b['source_refs']==x['source_refs'],sid)
        require(ev['source_url']==sources[ev['source_ref']]['url'],sid)
        require(set(x['relationships']['related_shortcuts'])<=set(shortcuts),sid)
        v=variants.get(sid)
        if v:
            require(v['action_ref']==action['id'] and v['keys_display']==keys[v['key_sequence_ref']]['keys_display'],sid)
        if any(obj.get('governance',{}).get('status')!='ACTIVE' for obj in (x,action)):
            continue
        pending=[]
        if sid in review['faixa']:
            pending.append(review['faixa'][sid])
        if sid in review['alternativas']:
            pending.append('Alternativas documentais pt-BR sem ensaio no Excel · '+', '.join(review['alternativas'][sid]))
        output.append(dict(id=sid,action=action['id'],title=x['title_pt_br'],description=x['description_pt_br'],
            aliases=x['aliases_pt_br'],category=x['category'],us=key['keys_display'],
            pt=v['keys_display'] if v else None,source=ev['source_url'],section=ev['source_section_legacy'],
            localSource=sources[v['source_ref']]['url'] if v else None,
            related=x['relationships']['related_shortcuts'],active=True,
            warnings=[r['Revisão técnica']['constatação'] for r in risks if r['Atalho']==sid]+pending))
    active={x['id'] for x in output}
    for x in output:
        x['related']=[k for k in x['related'] if k in active]
    return output


if __name__=='__main__':
    archive()
    print('Atalhos ativos',len(compile_catalog(load())))
