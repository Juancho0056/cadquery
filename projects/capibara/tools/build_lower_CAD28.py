"""CAD28: constrained refinement of CAD27 exterior. Millimetres."""
import numpy as np
import trimesh
from scipy.sparse import coo_matrix,diags

def smooth_belt(v,f):
    m=trimesh.Trimesh(v,f,process=False)
    normal=m.vertex_normals
    radial=np.c_[v[:,:2],np.zeros(len(v))]
    radial/=np.maximum(np.linalg.norm(radial,axis=1)[:,None],1e-12)
    t=np.clip((v[:,2]-18)/2,0,1);t=t*t*(3-2*t)
    weight=t*np.clip((np.sum(normal*radial,axis=1)-.35)/.45,0,1)
    sharp=m.face_adjacency_edges[m.face_adjacency_angles>np.deg2rad(32)]
    weight[np.unique(sharp)]=0
    e=m.edges_unique;i,j=e.T
    M=coo_matrix((np.ones(2*len(e)),(np.r_[i,j],np.r_[j,i])),shape=(len(v),len(v))).tocsr()
    M=diags(1/np.maximum(np.asarray(M.sum(axis=1)).ravel(),1))@M
    a=v.copy()
    for _ in range(5):
        for factor in (.45,-.47):
            a+=factor*weight[:,None]*(M@a-a)
            d=a-v;a=v+d*np.minimum(1,.10/np.maximum(np.linalg.norm(d,axis=1),1e-12))[:,None]
    a[weight==0]=v[weight==0]
    for _ in range(20):
        trial=trimesh.Trimesh(a,f,process=False)
        bad=(np.sum(trial.face_normals*m.face_normals,axis=1)<=0)|(trial.area_faces<1e-10)
        if not np.any(bad):break
        a[np.unique(f[bad])]=v[np.unique(f[bad])]
    else:raise ValueError('Unable to preserve face orientations')
    return a

def colors(v,f):
    m=trimesh.Trimesh(v,f,process=False);q=m.triangles_center
    x,y,z=q.T;r=np.hypot(x,y);n=m.face_normals;out=np.zeros(len(f),np.uint8)
    for deg in range(0,360,30):
        theta=np.deg2rad(deg);u=np.array([np.cos(theta),np.sin(theta)]);t=np.array([-u[1],u[0]])
        facing=n[:,:2]@u
        select=(q[:,:2]@u>r*.96)&(abs(q[:,:2]@t)<2.7)&(z>=19.1)&(z<=21.9)&(facing>.65)&(r>30)
        out[select]=1
    return out
