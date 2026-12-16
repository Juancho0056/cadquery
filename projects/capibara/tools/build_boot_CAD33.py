"""Local stepped magnet pockets in original boot meshes; no global remesh."""
import numpy as np
import trimesh
import vtk
from vtk.util.numpy_support import vtk_to_numpy
from build_arm_union_CAD07 import polydata
from build_base_CAD33 import (CENTERS,SOLE_DATUM,MAGNET_SEAT_DIAMETER,MAGNET_SEAT_DEPTH,COVER_SEAT_DIAMETER,COVER_SEAT_DEPTH)

def checked_mesh(v,f):
    m=trimesh.Trimesh(v,f,process=False)
    if not m.is_watertight or not m.is_winding_consistent or m.volume<=0 or np.any(m.area_faces<=0) or len(m.split(only_watertight=False))!=1:raise ValueError('Invalid boot mesh')
    return m

def cut_step(v,f,x,y,top):
    levels=[(SOLE_DATUM-5,COVER_SEAT_DIAMETER/2),(SOLE_DATUM+COVER_SEAT_DEPTH,COVER_SEAT_DIAMETER/2),(SOLE_DATUM+COVER_SEAT_DEPTH,MAGNET_SEAT_DIAMETER/2),(top,MAGNET_SEAT_DIAMETER/2)]
    n=96;theta=np.arange(n)*2*np.pi/n+(0.021 if x>0 else 0.)
    cv=np.vstack([np.c_[x+r*np.cos(theta),y+r*np.sin(theta),np.full(n,z)] for z,r in levels]+[[[x,y,levels[0][0]],[x,y,top]]]);cf=[]
    for j in range(3):
        for i in range(n):
            a=j*n+i;b=j*n+(i+1)%n;c=b+n;d=a+n;cf.extend([(a,b,c),(a,c,d)])
    for i in range(n):
        j=(i+1)%n;cf.extend([(4*n,j,i),(4*n+1,3*n+i,3*n+j)])
    cutter=checked_mesh(cv,np.array(cf));b=vtk.vtkBooleanOperationPolyDataFilter();b.SetOperationToDifference();b.SetTolerance(1e-6)
    b.SetInputData(0,polydata(v,f));b.SetInputData(1,polydata(cutter.vertices,cutter.faces));b.Update()
    c=vtk.vtkCleanPolyData();c.SetInputConnection(b.GetOutputPort());c.SetTolerance(0);c.Update();d=c.GetOutput()
    if not d.GetNumberOfPolys():raise ValueError('Empty boolean')
    w=vtk_to_numpy(d.GetPoints().GetData()).copy();g=vtk_to_numpy(d.GetPolys().GetConnectivityArray()).reshape(-1,3).copy()
    m=trimesh.Trimesh(w,g,process=False);print('boolean',m.is_watertight,m.is_winding_consistent,m.volume,m.area_faces.min(),flush=True)
    if not m.is_watertight:
        edges=m.edges_unique[np.bincount(m.edges_unique_inverse,minlength=len(m.edges_unique))==1]
        p=w[np.unique(edges)]
        if len(edges)!=3 or len(p)!=3 or np.linalg.norm(np.ptp(p,axis=0))>.05 or np.max(np.hypot(p[:,0]-x,p[:,1]-y))>4.2 or np.max(p[:,2])>top+.01:raise ValueError('Boolean left nonlocal or large opening')
        if not trimesh.repair.fill_holes(m):raise ValueError('Unable to close local triangle')
        w,g=m.vertices.copy(),m.faces.copy()
    checked_mesh(w,g)
    return w,g

def locator(v,f):
    l=vtk.vtkOBBTree();l.SetDataSet(polydata(v,f));l.BuildLocator();return l

def hits(l,x,y):
    p=vtk.vtkPoints();ids=vtk.vtkIdList();l.IntersectWithLine([x,y,-30],[x,y,30],p,ids)
    return [float(p.GetPoint(i)[2]) for i in range(p.GetNumberOfPoints())]

def build_boot(v,f,side):
    x,y=CENTERS[side];top=SOLE_DATUM+COVER_SEAT_DEPTH+MAGNET_SEAT_DEPTH
    old=checked_mesh(v,f);l=locator(v,f);samples=[]
    for r in [0,1,2,3.1,4.1,4.5]:
        for a in np.linspace(0,2*np.pi,32,endpoint=False):
            p=hits(l,x+r*np.cos(a),y+r*np.sin(a))
            if len(p)!=2:raise ValueError('Unexpected wall interval '+side)
            samples.append(p)
    minwall=min(p[1]-top for p in samples)
    if minwall<1.6:raise ValueError('Insufficient residual wall '+side)
    w,g=cut_step(v,f,x,y,top)
    m=checked_mesh(w,g);l=locator(w,g);errors=[]
    for r,target in [(0,top),(1.5,top),(2.9,top),(3.3,SOLE_DATUM+COVER_SEAT_DEPTH),(3.85,SOLE_DATUM+COVER_SEAT_DEPTH)]:
        for a in np.linspace(0,2*np.pi,32,endpoint=False):
            p=hits(l,x+r*np.cos(a),y+r*np.sin(a))
            if len(p)!=2:raise ValueError('Invalid cut interval '+side)
            errors.append(abs(p[0]-target))
    if max(errors)>.015 or not 0<old.volume-m.volume<200:raise ValueError('Unexpected pocket geometry '+side)
    from scipy.spatial import cKDTree
    remote=(np.hypot(v[:,0]-x,v[:,1]-y)>4.2)|(v[:,2]>top+.1)
    deviation=float(cKDTree(w).query(v[remote])[0].max())
    if deviation>1e-4:raise ValueError('Remote surface changed '+side)
    return w,g,{'side':side,'center_xy_mm':[x,y],'source_first_interval_min_mm':min(b-a for a,b in samples),'sampled_residual_wall_mm':minwall,'max_axial_error_mm':max(errors),'remote_vertices_checked':int(remote.sum()),'remote_max_deviation_mm':deviation,'removed_volume_mm3':float(old.volume-m.volume),'triangles':len(g)}
