"""CAD35 preliminary oblique mask footprint search; not certification of an attachment."""
import numpy as np
import vtk
from build_belt_CAD35 import locator

def ray(l,d,u,a,z):
    c=a*u+np.array([0,0,z]);p=vtk.vtkPoints();ids=vtk.vtkIdList()
    l.IntersectWithLine(c-70*d,c+70*d,1e-7,p,ids)
    q=np.sort(np.array([np.dot(p.GetPoint(i),d) for i in range(p.GetNumberOfPoints())]))
    if len(q):q=q[np.r_[True,np.diff(q)>1e-5]]
    return list(zip(q[::2],q[1::2])) if len(q)%2==0 else []

def audit(helmet,mask,body_upper):
    ls={k:locator(*v) for k,v in {'h':helmet,'m':mask,'b':body_upper}.items()}
    def valid(d,u,a,z):
        m=ray(ls['m'],d,u,a,z);h=ray(ls['h'],d,u,a,z);b=ray(ls['b'],d,u,a,z)
        for mi,mj in m:
            for hi,hj in h:
                if not (0<=hi-mj<=4 and mj-mi>=.8 and hj-hi>=1.6):continue
                if any(bi<hi and bj>mj for bi,bj in b):continue
                return (mj-mi,hj-hi,hi-mj)
        return None
    best=[];tested=0;validcenters=0
    for ang in range(-60,61,15):
        t=np.deg2rad(ang);d=np.array([np.sin(t),np.cos(t),0]);u=np.array([np.cos(t),-np.sin(t),0])
        for a in np.arange(-36,36.01,1):
            for zz in np.arange(69,105.01,1):
                tested+=1
                if valid(d,u,a,zz) is None:continue
                validcenters+=1;rows=[]
                for r in (0,1.55,3.1):
                    for phi in np.linspace(0,2*np.pi,16,endpoint=False):
                        p=valid(d,u,a+r*np.cos(phi),zz+r*np.sin(phi))
                        if p:rows.append(p)
                best.append((len(rows),ang,float(a),float(zz),np.min(rows,0).tolist(),np.max(rows,0).tolist()))
    return {'tested_centers_and_axes':tested,'centers_passing_single_ray':validcenters,'samples_per_footprint':48,'full_footprints':sum(x[0]==48 for x in best),'best':sorted(best,reverse=True)[:10],'criteria':'mask interval >=0.8 mm, shell interval >=1.6 mm, gap 0..4 mm, no Body_upper in gap; preliminary only','status':'No seats cut. Even a full footprint would require additional wall, depth and retention checks.'}
