"""Read-only registration and magnetic seat measurements. Assembly is a provisional reference."""
import itertools
import numpy as np
from scipy.spatial import cKDTree

def rigid_indexed(a,b):
    if a.shape!=b.shape:raise ValueError('Indexed vertex count mismatch')
    x=a-a.mean(0);y=b-b.mean(0);u,_,v=np.linalg.svd(x.T@y);r=u@v
    if np.linalg.det(r)<0:raise ValueError('Reflection not permitted')
    t=b.mean(0)-a.mean(0)@r;err=np.linalg.norm(a@r+t-b,axis=1)
    if err.max()>1e-4:raise ValueError('Indexed correspondence is not rigid')
    return r,t,float(err.max())

def rotations():
    for perm in itertools.permutations(range(3)):
        for signs in itertools.product((-1,1),repeat=3):
            r=np.eye(3)[:,perm]*np.array(signs)
            if np.linalg.det(r)>0:yield r

def register_revision(a,b):
    """Register revised vertices to original plate using preserved vertices.
    Only axis-permutation orientations are supported; reject ambiguous matches.
    """
    tree=cKDTree(b);sample=a[::max(1,len(a)//300)];results=[]
    for r in rotations():
        ar=a@r;t=(b.min(0)+b.max(0)-ar.min(0)-ar.max(0))/2
        d,_=tree.query(sample@r+t);results.append((float(np.mean(d<.001)),r,t))
    results.sort(key=lambda x:x[0],reverse=True);score,r,t=results[0]
    d,_=tree.query(a@r+t);fraction=float(np.mean(d<.001))
    if fraction<.55 or score-results[1][0]<.03:raise ValueError(f'Ambiguous registration: {fraction:.3f}, {results[1][0]:.3f}')
    return r,t,dict(matched_vertex_fraction=fraction,runner_up_sample_fraction=results[1][0],median_vertex_distance_mm=float(np.median(d)),p95_vertex_distance_mm=float(np.quantile(d,.95)))

def circular_floors(mesh):
    """Recognize planar disk-like floor patches near diameter 6.2 mm, not all openings."""
    result=[]
    for ids in mesh.facets:
        area=float(mesh.area_faces[ids].sum())
        if not 29.8<area<30.7 or len(ids)<25:continue
        c=np.average(mesh.triangles_center[ids],axis=0,weights=mesh.area_faces[ids]);n=mesh.face_normals[ids[0]]
        v=mesh.vertices[np.unique(mesh.faces[ids])];r=np.linalg.norm(v-c,axis=1);radius=float(r.max())
        if not 3.07<radius<3.15:continue
        result.append(dict(floor=c.tolist(),normal=n.tolist(),radius_mm=radius,area_mm2=area,faces=len(ids)))
    return result

def planar_floors(mesh):
    """Faster planar grouping for dense meshes; does not certify connectivity."""
    n=mesh.face_normals;c=mesh.triangles_center;area=mesh.area_faces
    keys=np.round(np.c_[n,np.sum(n*c,axis=1)],4)
    _,ids=np.unique(keys,axis=0,return_inverse=True);sums=np.bincount(ids,weights=area);counts=np.bincount(ids)
    out=[]
    for i in np.where((sums>29.8)&(sums<30.7)&(counts>=25))[0]:
        f=np.flatnonzero(ids==i);ctr=np.average(c[f],axis=0,weights=area[f]);v=mesh.vertices[np.unique(mesh.faces[f])];radius=np.linalg.norm(v-ctr,axis=1).max()
        if 3.07<radius<3.15:out.append(dict(floor=ctr.tolist(),normal=n[f[0]].tolist(),radius_mm=float(radius),area_mm2=float(sums[i]),faces=len(f)))
    return out

def pair_metrics(a,n,b,m,thickness=2.7):
    a,n,b,m=map(np.asarray,(a,n,b,m));delta=b-a;axial=float(delta@n);offset=float(np.linalg.norm(delta-axial*n));angle=float(np.degrees(np.arccos(np.clip(-n@m,-1,1))))
    return dict(center_distance_mm=float(np.linalg.norm(delta)),axial_mm=axial,lateral_mm=offset,axis_error_deg=angle,nominal_gap_mm=axial-thickness,screen_pass=bool(offset<=.2 and angle<=5 and 0<=axial-thickness<=4))
