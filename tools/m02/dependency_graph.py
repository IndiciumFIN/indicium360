"""Explicit dependency graph for pinned inventory; no deletion authorization."""
import base64
from collections import deque
from tree_inventory import inventory

def analyze(repo, commit, declarations, changed=()):
    doc=inventory(repo,commit)
    nodes={r['path_b64'] for r in doc['entries'] if r['type']!='tree'}
    edges={n:set() for n in nodes}; missing=[]; seen=set()
    for row in declarations:
        a,b=row['source'],row['target']
        if (a,b) in seen: raise ValueError('DUPLICATE_EDGE')
        seen.add((a,b))
        if a not in nodes or b not in nodes: missing.append([a,b]); continue
        edges[a].add(b)
    reverse={n:set() for n in nodes}
    for a,targets in edges.items():
        for b in targets: reverse[b].add(a)
    # Iterative Kosaraju: exact strongly connected components, no recursion.
    visited=set(); order=[]
    for root in sorted(nodes):
        if root in visited: continue
        visited.add(root); stack=[(root,iter(sorted(edges[root])))]
        while stack:
            n,it=stack[-1]
            child=next(it,None)
            if child is None: order.append(n); stack.pop()
            elif child not in visited:
                visited.add(child); stack.append((child,iter(sorted(edges[child]))))
    visited=set(); cycles=[]
    for root in reversed(order):
        if root in visited: continue
        component={root}; visited.add(root); stack=[root]
        while stack:
            for child in reverse[stack.pop()]:
                if child not in visited:
                    visited.add(child); component.add(child); stack.append(child)
        if len(component)>1 or root in edges[root]: cycles.append(sorted(component))
    def closure(seeds):
        reached=set(seeds); q=deque(sorted(seeds))
        while q:
            for a in sorted(reverse[q.popleft()]):
                if a not in reached: reached.add(a); q.append(a)
        return reached
    cyclic={n for group in cycles for n in group}
    blocked=closure(cyclic)-cyclic
    changed=set(changed)
    if not changed<=nodes: raise ValueError('UNKNOWN_CHANGED_NODE')
    impacted=closure(changed)
    direct={a for n in changed for a in reverse[n]}-changed
    return {'commit':commit,'tree':doc['tree'],'node_count':len(nodes),'edge_count':sum(map(len,edges.values())), 'missing':sorted(missing),'cycle_components':sorted(cycles),'cyclic_nodes':sorted(cyclic),'blocked_by_cycle':sorted(blocked),'cycle_or_blocked':sorted(cyclic|blocked),'impacted':sorted(impacted),'direct_impact':sorted(direct),'transitive_only_impact':sorted(impacted-changed-direct),'undeclared_sources':sorted(nodes-{a for a,b in seen}), 'coverage':'DECLARED_ONLY','deletion_authorized':False}

if __name__=='__main__':
    import argparse,json
    p=argparse.ArgumentParser();p.add_argument('repo');p.add_argument('commit');p.add_argument('declarations');p.add_argument('--changed',nargs='*',default=[]);a=p.parse_args()
    with open(a.declarations,encoding='utf8') as f: rows=json.load(f)
    r=analyze(a.repo,a.commit,rows,a.changed);print(json.dumps(r,indent=2));raise SystemExit(2 if r['missing'] or r['cycle_or_blocked'] else 0)
