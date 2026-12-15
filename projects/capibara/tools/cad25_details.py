"""Paint zones and measured details; all decorations are integrated solid geometry."""
import numpy as np
import vtk
from build_back_CAD25 import ACCENTS, VENTS, panel_plane, fin_details, panel_rows
from cad19_chest_colors import inside
from build_arm_union_CAD07 import polydata

def back_colors(v,f):
    q=np.asarray(v)[np.asarray(f)].mean(1);x,y,z=q.T
    out=np.zeros(len(f),np.uint8)
    for n,p in ACCENTS:
        c=panel_plane(n)
        out[inside(q[:,[0,2]],p)&(y-(c[0]*x+c[1]*z+c[2])>.05)]=1
    return out

def fin_colors(k,v,f):
    q=np.asarray(v)[np.asarray(f)].mean(1);x,y,z=q.T
    rows=np.array(panel_rows(k));zs=rows[:,0];xc=np.interp(z,zs,rows[:,1]);top=np.interp(z,zs,rows[:,3]+rows[:,4]);halves=rows[:,2]*.61;halves[[0,-1]]=rows[[0,-1],2]*.42;half=np.interp(z,zs,halves)
    out=((z>=zs[0]-1e-5)&(z<=zs[-1]+1e-5)&(abs(x-xc)<=half+1e-5)&(y>top+.02)).astype(np.uint8)
    for xx,zz,yy in fin_details(k):
        out[((x-xx)**2+(z-zz)**2<1.8**2)&(y>yy+.05)]=0
    if set(np.unique(out))!={0,1}:raise ValueError('Missing bicolor fin zone '+k)
    return out

def check_details(meshes):
    def loc(m):
        l=vtk.vtkStaticCellLocator();l.SetDataSet(polydata(m.vertices,m.faces));l.BuildLocator();return l
    def hit(l,x,y,z):
        t=vtk.reference(0.);p=[0.,0.,0.];pc=[0.,0.,0.];s=vtk.reference(0);c=vtk.reference(0)
        if not l.IntersectWithLine([x,y+8,z],[x,y-8,z],1e-8,t,p,pc,s,c):raise ValueError('Missing detail surface')
        return p[1]
    l=loc(meshes['back']);vents=[]
    for n,p,depth in VENTS:
        x,z=np.mean(p,axis=0);y=float(panel_plane(n)@[x,z,1]);actual=y-hit(l,x,y,z)
        if abs(actual-depth)>.01:raise ValueError('Vent depth '+n)
        vents.append({'zone':n,'depth_mm':actual,'target_mm':depth})
    circles=[]
    for k in ('L','C','R'):
        l=loc(meshes[k])
        for x,z,y in fin_details(k):
            floor=hit(l,x,y,z);rim=hit(l,x+1.4,y,z);depth=rim-floor
            if abs(depth-.6)>.02:raise ValueError('Circular detail depth '+k)
            circles.append({'zone':k,'depth_mm':depth})
    return {'vents':vents,'circles':circles}
