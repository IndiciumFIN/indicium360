"""Read-only complementary diagnostics for the open executions. Never approves or publishes.

Brought in from EFX_EXEC38_Candidato_v0.1.0 (candidate.py). Run with
``python3 -B -m tools.efx.exec38_diagnostics <checkout>``; it needs full history.
"""
import argparse, collections, hashlib, json, pathlib, subprocess, re, sys
P=pathlib.Path
OPEN={'PARCIAL','PLANEJADO','PENDENTE','EM_EXECUCAO'}
LEDGER='registers/execution/r.e.execution-ledger.register.json'
BASE='204f1fa40ac31e0fec3f308622f13818b6d4aa28'
IDS={47,48,49,*range(63,98)}
def digest(b): return hashlib.sha256(b).hexdigest()
def git(root,*args): return subprocess.check_output(['git','-C',str(root),*args],timeout=60)
def read(root,path): return json.loads((root/path).read_text(encoding='utf-8'))
def plan(d): return [e['completion_plan'] for e in d['entries'] if e.get('completion_plan',{}).get('items')][-1]
def census(d):
 p=plan(d); rows=p['items']; counts=collections.Counter(x['status'] for x in rows); ids=[x['id'] for x in rows]; opened=[x for x in rows if x['status'] in OPEN]
 return {'counts':dict(counts),'open':len(opened),'declared':p['remaining'],'delta':p['remaining']-len(opened),'duplicates':[k for k,v in collections.Counter(ids).items() if v>1]}
def tree(root,ref):
 out={}
 for line in git(root,'ls-tree','-rz',ref).split(b'\0'):
  if line:
   meta,path=line.split(b'\t',1); mode,kind,sha=meta.decode().split(); out[path.decode()]={'mode':mode,'kind':kind,'sha':sha}
 return out
def compare(a,b):
 return {'only_source':sorted(a.keys()-b.keys()),'only_candidate':sorted(b.keys()-a.keys()),'changed':sorted(k for k in a.keys()&b.keys() if a[k]!=b[k])}
def duplicates(t):
 g=collections.defaultdict(list)
 for p,x in t.items(): g[x['sha']].append(p)
 return {k:sorted(v) for k,v in g.items() if len(v)>1}
def graph(rows):
 ids={x['id'] for x in rows}; edges={x['id']:x.get('dependencies',[]) for x in rows}; visiting=set(); done=set(); cycles=[]; missing=[]
 def visit(k):
  if k in visiting: cycles.append(k); return
  if k in done:return
  visiting.add(k)
  for dep in edges[k]:
   if not isinstance(dep,str) or dep not in ids: missing.append([k,dep])
   else:visit(dep)
  visiting.remove(k);done.add(k)
 for k in edges:visit(k)
 return {'cycles':cycles,'unresolved':missing}
def criteria(row):
 c=row.get('formal_closure_check',{}).get('criteria',[]); ids=[x['id'] for x in c]
 return {'missing':sorted({f'CHK-{i:02}' for i in range(1,14)}-set(ids)), 'duplicates':len(ids)-len(set(ids)), 'open':[x['id'] for x in c if x.get('status') not in {'APROVADO','NAO_APLICAVEL'}], 'unsubstantiated':[x['id'] for x in c if x.get('status')=='APROVADO' and not x.get('evidence')]}
def fingerprint(paths): return digest(json.dumps(paths,sort_keys=True,separators=(',',':')).encode())
def run(root):
 raw=(root/LEDGER).read_bytes(); d=json.loads(raw); p=plan(d); rows=p['items']; active=[x for x in rows if x['status'] in OPEN]; actual={int(x['id'].split('-')[1]) for x in active}; hist={x['id']:x for x in d['entries']}; head=git(root,'rev-parse','HEAD').decode().strip(); t=tree(root,head); src=tree(root,'6dfec93cadf69ff8f872e324518e23db3871dea5'); counts=census(d)
 report={'baseline':BASE,'head':head,'ledger_sha256':digest(raw),'ledger_version':d['version'],'census':counts,'scope_drift':sorted(actual^IDS),'inventory':compare(src,t),'duplicate_candidates':duplicates(t),'dependency_diagnostics':graph(list({x['id']:x for x in d['entries']+rows}.values())),'inventory_fingerprint':fingerprint(t),'scripts_tests_workflows':sorted(k for k in t if k.startswith(('tools/','validators/','tests/','.github/workflows/'))),'executions':[],'publication':'DISABLED','formal_approval':'NOT_INFERRED'}
 for x in active:
  row=x if 'formal_closure_check' in x else hist.get(x['id'],x); report['executions'].append({'id':x['id'],'activity':x['activity'],'status':x['status'],'criteria':criteria(row),'dependencies':x.get('dependencies',[]),'disposition':'REVIEW_REQUIRED'})
 return report
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('root',type=P);args=a.parse_args();print(json.dumps(run(args.root),ensure_ascii=False,indent=2))
