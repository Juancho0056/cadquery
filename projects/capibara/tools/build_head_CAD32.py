"""CAD32: local refinement and revolved side discs, assembly mm."""
import numpy as np
import trimesh
from scipy.sparse import coo_matrix,diags
DISC_PROFILE=[(26.515,0),(26.515,6.15),(26.70,6.36),(27.25,6.36),(27.55,6.18),(27.55,5.12),(27.80,4.95),(29.22,4.95),(29.54,4.62),(29.54,0)]
def disc(side,center):
    import cadquery as cq
    s=cq.Workplane('XY').polyline(DISC_PROFILE).close().revolve(360,(0,0,0),(1,0,0)).val()
    if side<0:s=s.mirror('YZ')
    s=s.translate((0,float(center[0]),float(center[1])))
    if not s.isValid() or len(s.Solids())!=1:raise ValueError('Invalid disc')
    return s

def refine(v,f,kind):
    m=trimesh.Trimesh(v,f,process=False);x,y,z=v.T;n=m.vertex_normals
    if kind=='mask':
        weight=np.clip((-n[:,1]-.55)/.35,0,1)*np.clip((z-88)/4,0,1)*np.clip((103-z)/3,0,1)*np.clip((18-abs(x))/4,0,1)
    elif kind=='helmet':
        weight=np.clip((n[:,1]-.45)/.4,0,1)*np.clip((y-12)/5,0,1)*np.clip((z-83)/5,0,1)*np.clip((103-z)/4,0,1)
    else:raise ValueError(kind)
    sharp=m.face_adjacency_edges[m.face_adjacency_angles>np.deg2rad(22)];weight[np.unique(sharp)]=0
    i,j=m.edges_unique.T
    M=coo_matrix((np.ones(2*len(i)),(np.r_[i,j],np.r_[j,i])),shape=(len(v),len(v))).tocsr()
    M=diags(1/np.maximum(np.asarray(M.sum(axis=1)).ravel(),1))@M
    a=v.copy()
    for _ in range(5):
        for factor in (.45,-.47):
            a+=factor*weight[:,None]*(M@a-a)
            d=a-v;a=v+d*np.minimum(1,.08/np.maximum(np.linalg.norm(d,axis=1),1e-12))[:,None]
    a[weight==0]=v[weight==0]
    for _ in range(20):
        trial=trimesh.Trimesh(a,f,process=False)
        bad=(np.sum(trial.face_normals*m.face_normals,axis=1)<=0)|(trial.area_faces<=1e-10)
        if not np.any(bad):return a
        a[np.unique(f[bad])]=v[np.unique(f[bad])]
    raise ValueError('Unable to preserve normals')

def mask_colors(v,f):
    m=trimesh.Trimesh(v,f,process=False);x,y,z=m.triangles_center.T;u=abs(x)
    top=np.interp(u,[2.,5.,12.,17.5],[83.8,83.85,84.5,85.6])
    bottom=np.interp(u,[2.,5.,12.,17.5],[80.,80.,80.8,82.05])
    return ((u>=2)&(u<=17.5)&(z>=bottom)&(z<=top)&(y<-25)&(m.face_normals[:,1]<-.25)).astype(np.uint8)
