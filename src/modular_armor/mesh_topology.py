"""Split disconnected polygon fans without moving geometry, for closed meshes."""
from collections import defaultdict
import numpy as np

def repair_fans(v,f):
    original=[tuple(p) for p in f];f=[list(p) for p in original]
    incident=[[] for _ in v];vs=list(map(tuple,v));bad=added=0
    for i,p in enumerate(original):
        if len(p)<3 or len(set(p))!=len(p):raise ValueError('degenerate polygon indices')
        for j in p:
            if not 0<=j<len(v):raise ValueError('invalid index')
            incident[j].append(i)
    for j,ids in enumerate(incident):
        if not ids:raise ValueError('loose vertex')
        around=defaultdict(list)
        for i in ids:
            p=original[i];k=p.index(j)
            around[p[k-1]].append(i);around[p[(k+1)%len(p)]].append(i)
        if any(len(q)!=2 for q in around.values()):raise ValueError('non-manifold edge')
        adj=defaultdict(list)
        for a,b in around.values():adj[a].append(b);adj[b].append(a)
        pending=set(ids);groups=[]
        while pending:
            i=pending.pop();stack=[i];group=[]
            while stack:
                t=stack.pop();group.append(t)
                for a in adj[t]:
                    if a in pending:pending.remove(a);stack.append(a)
            groups.append(group)
        if len(groups)>1:
            bad+=1
            for group in groups[1:]:
                new=len(vs);vs.append(vs[j]);added+=1
                for i in group:f[i][original[i].index(j)]=new
    vv=np.asarray(vs)
    assert all(np.array_equal(vv[p],np.asarray(v)[list(q)]) for p,q in zip(f,original))
    return vv,f,dict(disconnected_vertices=bad,added_vertices=added)
