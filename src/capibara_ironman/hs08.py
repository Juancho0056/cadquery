"""HS08 open-face helmet. Authored exterior, vertically swept head cavity. mm."""
import sys,json
from pathlib import Path
import numpy as np
from scipy.spatial import ConvexHull
import cadquery as cq
from .dorsal import wire, sample_polygon
from shapely.geometry import Polygon
from .measure import CX,read_objects

STATIONS=[(54.0,19.6,-9.0,21.1),(59,20.2,-15.0,22.0),(69,20.6,-18.5,22.3),(77,20.1,-24.0,21.2),(83,18.8,-23.0,19.3),(87.8,15.2,-19.3,15.5),(90.0,8.4,-11.0,9.5)]
ANGLES=np.deg2rad([0,30,60,90,120,150,180,210,240,270,300,330])
def hull(points):
    pts=np.asarray(points,float); h=ConvexHull(pts); faces=[]
    for tri,eq in zip(h.simplices,h.equations):
        p=pts[tri]
        if np.dot(np.cross(p[1]-p[0],p[2]-p[0]),eq[:3])<0:p=p[::-1]
        faces.append(cq.Face.makeFromWires(wire(p)))
    s=cq.Solid.makeSolid(cq.Shell.makeShell(faces)).clean()
    assert s.isValid() and s.Volume()>0
    return s
def exterior():
    pts=[]
    for z,w,front,back in STATIONS:
        for t in ANGLES:
            y=np.sin(t)*(back if np.sin(t)>=0 else -front);pts.append((CX+w*np.cos(t),y,z))
    return hull(pts), np.array(pts)
def swept_head(source):
    v,f=read_objects(source)[4];v=v[v[:,2]>=53.3]
    isear=(v[:,2]>82.0)&(abs(v[:,0]-CX)>7.5)&(v[:,1]>1.0)
    p=v[~isear].copy();p[:,0]=CX+(p[:,0]-CX)*1.045;p[:,1]*=1.04;p[:,2]+=.65
    dirs=np.array([(np.cos(a)*np.cos(b),np.sin(a)*np.cos(b),np.sin(b)) for a in np.linspace(0,2*np.pi,24,endpoint=False) for b in np.linspace(0,np.pi/2,7)])
    p=p[np.unique(np.argmax(p@dirs.T,axis=0))];center=np.array([CX,0,68]);p=center+(p-center)*np.array([1.025,1.025,1.015]);low=p.copy();low[:,2]=40
    cavity=hull(np.vstack([p,low]))
    for sign in (-1,1):
        q=v[isear & ((v[:,0]-CX)*sign>0)].copy(); assert len(q)>20
        c=np.array([CX+sign*10.8,6.8,85.]);q=c+(q-c)*np.array([1.30,1.30,1.0]);q[:,2]+=.65
        mn=q.min(0);mx=q.max(0);mn[2]=40;mx[2]=95
        cavity=cavity.fuse(cq.Solid.makeBox(*(mx-mn),cq.Vector(*mn))).clean()
    return cavity
def yz_prism(p):
    return cq.Solid.extrudeLinear(wire([(CX-35,y,z) for y,z in p]),[],cq.Vector(70,0,0))
def build(source):
    outer,pts=exterior();inner=swept_head(source)
    opening=yz_prism([(-40,49),(2,49),(2,55),(-5,59),(-9,64),(-12,72),(-15,77),(-20,79.0),(-40,79.0)])
    shell=outer.cut(inner,opening).clean();print('shell',shell.isValid(),len(shell.Solids()),shell.Volume(),flush=True)
    for sign in (-1,1):
        axis=cq.Vector(sign,0,0);center=cq.Vector(CX+sign*17.8,1.8,72.8)
        disk=cq.Solid.makeCylinder(5.7,3.1,center,axis)
        rim=cq.Solid.makeCone(5.7,4.9,.85,center+axis*3.1,axis)
        face=cq.Solid.makeCylinder(4.35,.48,center+axis*3.9,axis)
        shell=shell.fuse(disk,rim,face).clean()
    e=ConvexHull(pts).equations; e=e[e[:,1]<-1e-8]; gold=[]
    for sign in (-1,1):
        p=np.array([(CX+sign*x,z) for x,z in [(0.65,80.4),(4.5,79.8),(10.7,80.6),(13.2,83.1),(10.1,85.9),(4.0,87.0),(.65,85.4)]])
        a,b=sign*.55,.48; ss=sample_polygon(p);y=np.max(-(ss[:,0,None]*e[:,0]+ss[:,1,None]*e[:,2]+e[:,3])/e[:,1],axis=1)
        c=float(np.min(y-a*(ss[:,0]-CX)-b*(ss[:,1]-82)))-.85
        co=np.array([a,b,c]); q=np.array(Polygon(p).buffer(-.45,join_style=2).exterior.coords[:-1]);assert len(q)==len(p)
        if Polygon(p).exterior.is_ccw!=Polygon(q).exterior.is_ccw:q=q[::-1]
        q=np.roll(q,-np.argmin(np.linalg.norm(q-p[0],axis=1)),axis=0)
        def yy(v):return np.c_[v[:,0]-CX,v[:,1]-82,np.ones(len(v))]@co
        rings=[wire([(x,0,z) for x,z in p]),wire([(x,d+.65,z) for (x,z),d in zip(p,yy(p))]),wire([(x,d,z) for (x,z),d in zip(q,yy(q))])]
        panel=cq.Solid.makeLoft(rings,ruled=True).clean();shell=shell.fuse(panel).clean();gold.append(dict(footprint=p.tolist(),plane=co.tolist()))
    shell=shell.cut(inner,opening).clean()
    for sign in (-1,1):
        x0=CX+6.8 if sign>0 else CX-16.0
        shell=shell.cut(cq.Solid.makeBox(9.2,11.0,12.0,cq.Vector(x0,1.4,83.0))).clean()
    shell=shell.cut(cq.Solid.makeCylinder(2.65,6.1,cq.Vector(CX,-14.8,80),cq.Vector(0,0,1))).clean()
    assert shell.isValid() and len(shell.Solids())==1 and shell.Volume()>0
    return shell,inner,gold
def main():
    source=sys.argv[1];out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
    shell,inner,gold=build(source);(out/'panels.json').write_text(json.dumps(gold,indent=2));cq.exporters.export(shell,str(out/'Casco_HS08.step'));cq.exporters.export(shell,str(out/'helmet.stl'),tolerance=.018,angularTolerance=.1);print('VALID',shell.Volume(),len(shell.Faces()),flush=True)
if __name__=='__main__':main()
