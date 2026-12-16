"""CAD35 local reinforcement below the original belt bridge. No magnet cut."""
import numpy as np
import trimesh
import vtk
from build_arm_union_CAD07 import polydata
CENTERS=((0.,-16.76,3.),(0.,13.75,3.5))

def locator(v,f):
    l=vtk.vtkStaticCellLocator();l.SetDataSet(polydata(v,f));l.BuildLocator();return l

def intervals(l,x,y):
    p=vtk.vtkPoints();ids=vtk.vtkIdList();l.IntersectWithLine([x,y,-10],[x,y,35],1e-7,p,ids)
    q=np.sort(np.array([p.GetPoint(i)[2] for i in range(p.GetNumberOfPoints())]))
    if len(q):q=q[np.r_[True,np.diff(q)>1e-5]]
    return list(zip(q[::2],q[1::2])) if len(q)%2==0 else []

def reinforce(v,f,source_v,source_f):
    if not np.array_equal(f,source_f) or v.shape!=source_v.shape:raise ValueError('Belt topology changed')
    # CAD27/28 left the underside unchanged, use original as the exact local datum.
    l=locator(source_v,f);m=trimesh.Trimesh(source_v,f,process=False);a=source_v.copy()
    for cx,cy,delta in CENTERS:
        r=np.hypot(source_v[:,0]-cx,source_v[:,1]-cy)
        idx=np.flatnonzero((r<5.5)&(source_v[:,2]<11))
        if not np.array_equal(v[idx],source_v[idx]):raise ValueError('Original bridge datum changed')
        for i in idx:
            x,y,z=source_v[i];p=intervals(l,x,y)
            if not p:continue
            bot,top=p[0]
            if top-bot<.3:continue
            q=np.clip((5.5-r[i])/(5.5-3.8),0,1);q=q*q*(3-2*q)
            a[i,2]-=delta*q*np.clip((top-z)/(top-bot),0,1)
    for _ in range(30):
        n=trimesh.Trimesh(a,f,process=False)
        bad=(np.sum(m.face_normals*n.face_normals,axis=1)<=0)|(n.area_faces<=1e-10)
        if not bad.any():break
        ids=np.unique(f[bad]);a[ids]=(a[ids]+source_v[ids])/2
    else:raise ValueError('Orientation safeguard failed')
    d=a-source_v;w=v+d;old=trimesh.Trimesh(v,f,process=False);new=trimesh.Trimesh(w,f,process=False)
    if not new.is_watertight or not new.is_winding_consistent or new.volume<=old.volume or np.any(new.area_faces<=1e-10) or np.any(np.sum(new.face_normals*old.face_normals,axis=1)<=0):raise ValueError('Invalid reinforced belt')
    if np.any(d[:,:2]) or np.any(d[:,2]>0) or np.any(d[source_v[:,2]>=11]):raise ValueError('Unexpected displacement')
    before=locator(v,f);after=locator(w,f);report=[]
    for cx,cy,delta in CENTERS:
        rows=[]
        for r in (0,1,2,2.9,3.1):
            for t in np.linspace(0,2*np.pi,32,endpoint=False):
                x=cx+r*np.cos(t);y=cy+r*np.sin(t);p=intervals(before,x,y);q=intervals(after,x,y)
                if not p or not q:raise ValueError('Missing footprint interval')
                rows.append([p[0][1]-p[0][0],q[0][1]-q[0][0],q[0][1]-p[0][1]])
        rows=np.array(rows)
        if rows[:,1].min()<4.55 or np.max(abs(rows[:,2]))>.01:raise ValueError('Insufficient reinforcement or changed inside surface')
        report.append({'center_xy_mm':[cx,cy],'samples':len(rows),'min_before_mm':float(rows[:,0].min()),'min_after_mm':float(rows[:,1].min()),'max_inside_change_mm':float(np.max(abs(rows[:,2]))),'cut_status':'not cut'})
    return w,{'changed_vertices':int(np.count_nonzero(np.linalg.norm(d,axis=1))),'max_displacement_mm':float(np.linalg.norm(d,axis=1).max()),'footprints':report,'volume_before_mm3':float(old.volume),'volume_after_mm3':float(new.volume)}
