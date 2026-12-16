"""CAD34: local rear exterior refinement, assembly mm; fixed topology and interfaces."""
import numpy as np
import trimesh
from scipy.sparse import coo_matrix,diags

def refine_rear(v,f):
    m=trimesh.Trimesh(v,f,process=False);x,y,z=v.T;n=m.vertex_normals
    def ramp(a):
        a=np.clip(a,0,1);return a*a*(3-2*a)
    weight=ramp((y-9)/6)*ramp((z-67)/5)*ramp((103-z)/4)*ramp((n[:,1]-.38)/.38)*ramp((22-abs(x))/5)
    sharp=m.face_adjacency_edges[m.face_adjacency_angles>np.deg2rad(30)]
    weight[np.unique(sharp)]=0
    i,j=m.edges_unique.T
    M=coo_matrix((np.ones(2*len(i)),(np.r_[i,j],np.r_[j,i])),shape=(len(v),len(v))).tocsr()
    M=diags(1/np.maximum(np.asarray(M.sum(axis=1)).ravel(),1))@M
    a=v.copy()
    for _ in range(10):
        for factor in (.4,):
            lap=M@a-a
            a+=factor*weight[:,None]*np.sum(lap*n,axis=1)[:,None]*n
            d=a-v;a=v+d*np.minimum(1,.18/np.maximum(np.linalg.norm(d,axis=1),1e-12))[:,None]
    a[weight==0]=v[weight==0]
    for _ in range(30):
        trial=trimesh.Trimesh(a,f,process=False)
        bad=(np.sum(trial.face_normals*m.face_normals,axis=1)<=0)|(trial.area_faces<=1e-10)
        if not np.any(bad):break
        a[np.unique(f[bad])]=v[np.unique(f[bad])]
    else:raise ValueError('Cannot preserve face orientations')
    if not trial.is_watertight or not trial.is_winding_consistent or trial.volume<=0:raise ValueError('Invalid refined helmet')
    changed=np.linalg.norm(a-v,axis=1)
    if changed.max()>.18000001 or np.any(changed[weight==0]):raise ValueError('Protected vertices changed')
    affected=np.any(changed[m.face_adjacency_edges]>0,axis=1)
    angles=m.face_adjacency_angles[affected];new=trial.face_adjacency_angles[affected]
    return a,{'vertices':len(v),'triangles':len(f),'changed_vertices':int((changed>0).sum()),'max_displacement_mm':float(changed.max()),'volume_before_mm3':float(m.volume),'volume_after_mm3':float(trial.volume),'affected_edge_mean_angle_before_deg':float(np.rad2deg(angles.mean())),'affected_edge_mean_angle_after_deg':float(np.rad2deg(new.mean())),'protected_vertices':int((weight==0).sum())}
