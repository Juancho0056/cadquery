#!/usr/bin/env python3
"""AD: replace the exterior annulus with a newly tessellated rotational profile.
Run in system Python; requires numpy, shapely>=2.1, trimesh, vtk.
"""
from pathlib import Path
import argparse,hashlib,io,json
import numpy as np
from shapely.geometry import Polygon
from shapely import constrained_delaunay_triangles

def rebuild(v,f):
    v=np.asarray(v,dtype=float);f=np.asarray(f,dtype=np.int64)
    c=v[f].mean(1);r=np.hypot(c[:,1]+.5,c[:,2]-35.5)
    mask=(r>3.6)&(r<5.7)&(c[:,0]<-55.4)
    p=f[mask];e=np.concatenate([p[:,[0,1]],p[:,[1,2]],p[:,[2,0]]]);_,inv,ct=np.unique(np.sort(e,axis=1),axis=0,return_inverse=True,return_counts=True);b=e[ct[inv]==1];adj={}
    for a,d in b:adj.setdefault(int(a),[]).append(int(d))
    if any(len(a)!=1 for a in adj.values()):raise ValueError('Branched ring boundary')
    loops=[]
    while adj:
        a=next(iter(adj));loop=[a];d=adj.pop(a)[0]
        while d!=a:loop.append(d);d=adj.pop(d)[0]
        loops.append(np.array(loop))
    if len(loops)!=2:raise ValueError('Expected two boundaries')
    loops.sort(key=lambda a:np.mean(np.hypot(v[a,1]+.5,v[a,2]-35.5)))
    inner,outer=loops
    if np.hypot(v[inner,1]+.5,v[inner,2]-35.5).max()>3.78 or np.hypot(v[outer,1]+.5,v[outer,2]-35.5).min()<5.55:raise ValueError('Unexpected ring limits')
    th=np.arange(192)*2*np.pi/192
    ang=np.arctan2(v[outer,2]-35.5,v[outer,1]+.5);outerx=np.interp(th,ang,v[outer,0],period=2*np.pi)
    ox=outerx.copy()
    for _ in range(8):ox=(np.roll(ox,1)+2*ox+np.roll(ox,-1))/4
    radii=[3.80,4.02,4.48,4.70,4.98,5.25,5.46]
    verts=[v];rings=[];n=len(v)
    for r in radii:
        if r==3.80:x=np.full(len(th),-58.96)
        elif r<=4.48:x=np.full(len(th),-59.14)
        elif r==4.70:x=np.full(len(th),-58.93)
        else:
            t=(r-4.70)/(5.66-4.70);x=(1-t)*(-58.93)+t*ox
        q=np.c_[x,-.5+r*np.cos(th),35.5+r*np.sin(th)];verts.append(q);rings.append(np.arange(n,n+len(th)));n+=len(th)
    w=np.concatenate(verts);newfaces=[]
    def band(a,b):
        xy=w[:,1:3];poly=Polygon(xy[b],holes=[xy[a]])
        if not poly.is_valid:raise ValueError('Invalid projected annular band')
        lut={tuple(xy[i]):int(i) for i in np.r_[a,b]}
        area=0.
        for t in constrained_delaunay_triangles(poly).geoms:
            pts=np.asarray(t.exterior.coords)[:3];ids=[lut[tuple(p)] for p in pts]
            cross=np.linalg.det(np.stack([pts[1]-pts[0],pts[2]-pts[0]]))
            if abs(cross)<1e-12:raise ValueError('Degenerate projected triangle')
            if cross>0:ids=ids[::-1]
            newfaces.append(ids);area+=t.area
        if abs(area-poly.area)>1e-7:raise ValueError('Band area mismatch')
    band(inner,rings[0])
    for a,b in zip(rings,rings[1:]):
        for i in range(len(a)):
            j=(i+1)%len(a);newfaces.extend([[a[i],b[j],b[i]],[a[i],a[j],b[j]]])
    band(rings[-1],outer)
    g=np.vstack([f[~mask],np.array(newfaces,dtype=np.int64)])
    if not np.array_equal(w[g[:int((~mask).sum())]],v[f[~mask]]):raise ValueError('Unmodified faces differ')
    used=np.unique(g);mapping=np.full(len(w),-1,dtype=np.int64);mapping[used]=np.arange(len(used))
    return w[used],mapping[g],dict(removed_faces=int(mask.sum()),new_faces=len(newfaces),fixed_faces=int((~mask).sum()),ring_segments=len(th),boundary_vertices=[len(inner),len(outer)])

def verify(v,f,w,g,report):
    import trimesh,vtk
    from vtk.util.numpy_support import numpy_to_vtk,numpy_to_vtkIdTypeArray
    m=trimesh.Trimesh(w,g,process=False)
    if not m.is_watertight or not m.is_winding_consistent or m.volume<=0 or len(m.split(only_watertight=False))!=1 or m.area_faces.min()<=0:raise ValueError('Invalid closed mesh')
    def locator(a,b):
        p=vtk.vtkPoints();p.SetData(numpy_to_vtk(np.ascontiguousarray(a),deep=True))
        c=vtk.vtkCellArray();c.SetData(numpy_to_vtkIdTypeArray(np.arange(0,3*(len(b)+1),3,dtype=np.int64),deep=True),numpy_to_vtkIdTypeArray(b.astype(np.int64).ravel(),deep=True))
        pd=vtk.vtkPolyData();pd.SetPoints(p);pd.SetPolys(c)
        l=vtk.vtkStaticCellLocator();l.SetDataSet(pd);l.BuildLocator();return l
    def hit(l,p,d):
        t=vtk.reference(0.);x=[0.,0.,0.];pc=[0.,0.,0.];s=vtk.reference(0);c=vtk.reference(0)
        if l.IntersectWithLine(p,np.asarray(p)+np.asarray(d)*60,1e-8,t,x,pc,s,c):return np.asarray(x)
        return None
    ll=locator(v,f);nn=locator(w,g);stats={}
    for role in ['lateral','superior','base','interior']:
        ds=[];miss=0
        if role=='interior':rays=[((-28,y,z),(-1,0,0)) for y in np.linspace(-5,5,41) for z in np.linspace(29,48,60)]
        else:
            rays=[]
            for r in ([0,1,2,2.8,3.1,3.3] if role=='lateral' else [0,1,2,2.8,3.3,3.8,4.4]):
                for t in np.linspace(0,2*np.pi,32,endpoint=False):
                    a,b=r*np.cos(t),r*np.sin(t)
                    p,d=((-65,-.5+a,35.5+b),(1,0,0)) if role=='lateral' else (((-44.5+a,-7.5+b,60),(0,0,-1)) if role=='superior' else ((-49+a,b,18),(0,0,1)))
                    rays.append((p,d))
        for p,d in rays:
            a,b=hit(ll,p,d),hit(nn,p,d)
            if (a is None)!=(b is None):miss+=1
            elif a is not None:ds.append(float(np.linalg.norm(a-b)))
        if miss or not ds or max(ds)>.005:raise ValueError('Protected surface changed: '+role)
        stats[role]=dict(hits=len(ds),misses_changed=miss,max_mm=max(ds))
    cells=vtk.vtkIdList();tri=w[g];lo=tri.min(1);hi=tri.max(1);pairs=set();checks=0
    for i in range(report['fixed_faces'],len(g)):
        nn.FindCellsWithinBounds(np.column_stack([lo[i],hi[i]]).ravel(),cells)
        j=np.array([cells.GetId(k) for k in range(cells.GetNumberOfIds())],dtype=int)
        j=j[(j!=i)&np.all(lo[j]<=hi[i],axis=1)&np.all(hi[j]>=lo[i],axis=1)]
        j=j[~np.any(np.isin(g[j],g[i]),axis=1)];checks+=len(j)
        for k in j:
            if vtk.vtkTriangle.TrianglesIntersect(*tri[i],*tri[k]):pairs.add(tuple(sorted((int(i),int(k)))))
    if pairs:raise ValueError('New nonadjacent triangle intersections')
    return dict(vertices=len(w),faces=len(g),volume_mm3=float(m.volume),reference_rays=stats,new_nonadjacent_pairs=len(pairs),triangle_tests=checks)

def main(project,out):
    folder=project/'generated'/'R13_04AA';manifest=json.loads((folder/'manifest.json').read_text(encoding='utf-8'))
    if manifest['revision']!='R13.04AA' or manifest['source_left_sha256']!='a843b4bfac3bbfacc8c0b0cfb9a21494ba19e0fb1a4356eb0b90aefb14de38e0':raise ValueError('Wrong AA source')
    raw=(folder/'forearm_L_candidate.npz').read_bytes()
    if hashlib.sha256(raw).hexdigest()!=manifest['asset_sha256']:raise ValueError('AA hash mismatch')
    with np.load(io.BytesIO(raw),allow_pickle=False) as a:v,f=a['vertices'],a['faces']
    if v.shape!=(manifest['vertices'],3) or f.shape!=(manifest['faces'],3) or not np.isfinite(v).all() or f.min()<0 or f.max()>=len(v):raise ValueError('Invalid AA source')
    w,g,r=rebuild(v,f);r.update(verify(v,f,w,g,r))
    out.mkdir(parents=True,exist_ok=False);p=out/'forearm_L_candidate.npz';np.savez_compressed(p,vertices=w,faces=g)
    r.update(revision='R13.04AD',status='Visual comparison only',source_aa_sha256=manifest['asset_sha256'],source_left_sha256=manifest['source_left_sha256'],asset_sha256=hashlib.sha256(p.read_bytes()).hexdigest())
    (out/'manifest.json').write_text(json.dumps(r,indent=2),encoding='utf-8');print(json.dumps(r,indent=2))
if __name__=='__main__':
    project=Path(__file__).resolve().parent.parent
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,default=project/'generated'/'R13_04AD');a=p.parse_args();main(project,a.output)
