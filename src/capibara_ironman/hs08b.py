"""HS08b: fixed open-muzzle helmet; independent polygonal exterior and gold face frame."""
import sys,json
from pathlib import Path
import numpy as np
import cadquery as cq
from scipy.spatial import ConvexHull
from shapely.geometry import Polygon
from .hs08 import hull,swept_head
from .dorsal import wire
from .measure import CX
STATIONS=[(54.4,18.5,-12.0,-10.0,19.6),(60,20.0,-23.5,-17.4,21.2),(70,20.6,-24.8,-19.5,21.8),(79,20.0,-25.0,-20.0,21.0),(84,18.4,-23.5,-19.0,19.6),(88.8,14.4,-19.3,-15.0,15.3),(91,7.8,-10.5,-8.0,9.5)]
def outer_hull():
    pts=[]
    for z,w,front,cheek,back in STATIONS:
        half=[(0,front),(.50*w,front+.45),(.85*w,cheek),(w,-2),(w,5),(.76*w,.78*back),(.40*w,back),(0,back)]
        pts += [(CX+s*x,y,z) for x,y in half for s in ((1,) if x==0 else (-1,1))]
    return hull(pts),ConvexHull(np.array(pts)).equations
def prism(p,y0,y1):return cq.Solid.extrudeLinear(wire([(CX+x,y0,z) for x,z in p]),[],cq.Vector(0,y1-y0,0))
OPEN=[(-14.8,49),(14.8,49),(13.0,58),(11.0,65),(10.8,73),(9.0,77.4),(6.2,79.5),(-6.2,79.5),(-9.0,77.4),(-10.8,73),(-11.0,65),(-13.0,58)]
BROW=[(-12.6,81.3),(-11.2,85.6),(-5.6,88.0),(-2.2,86.6),(2.2,86.6),(5.6,88.0),(11.2,85.6),(12.6,81.3),(8.0,80.5),(-8.0,80.5)]
CHEEK=[(12.8,81.1),(15.5,78.0),(16.7,73.6),(15.5,66.0),(13.7,60.5),(11.9,61.2),(11.0,66.7),(11.3,73.0),(9.5,77.8)]
VISOR=[(-12.0,82.0),(-8.0,81.1),(0,80.95),(8.0,81.1),(12.0,82.0),(11.1,80.25),(7.7,79.9),(0,79.8),(-7.7,79.9),(-11.1,80.25)]
def panel(p,eq,a,b,rise,bevel,slot,base_plane=None):
    p=np.array([(CX+x,z) for x,z in p]); poly=Polygon(p);assert poly.is_valid
    e=eq[eq[:,1]<-1e-8]; ss=p
    y=np.max(-(ss[:,0,None]*e[:,0]+ss[:,1,None]*e[:,2]+e[:,3])/e[:,1],axis=1)
    c=float(np.min(y-a*(ss[:,0]-CX)-b*(ss[:,1]-80)))-rise if base_plane is None else base_plane
    co=np.array([a,b,c]);q=np.array(poly.buffer(-bevel,join_style=2).exterior.coords[:-1]);assert len(q)==len(p),(len(q),len(p))
    if Polygon(p).exterior.is_ccw!=Polygon(q).exterior.is_ccw:q=q[::-1]
    q=np.roll(q,-np.argmin(np.linalg.norm(q-p[0],axis=1)),axis=0)
    def yy(v):return np.c_[v[:,0]-CX,v[:,1]-80,np.ones(len(v))]@co
    rings=[wire([(x,0,z) for x,z in p]),wire([(x,d+.65,z) for (x,z),d in zip(p,yy(p))]),wire([(x,d,z) for (x,z),d in zip(q,yy(q))])]
    sh=cq.Solid.makeLoft(rings,ruled=True).clean();assert sh.isValid()
    return sh,dict(footprint=p.tolist(),plane=co.tolist(),slot=slot)
def build(source):
    outer,eq=outer_hull();inner=swept_head(source);opening=prism(OPEN,-45,-9)
    details=[];colors=[]
    for p,a,b,r,bv,slot in [(BROW,0,.58,.85,.43,1),(VISOR,0,.58,2.15,.12,5)]:
        sh,co=panel(p,eq,a,b,r,bv,slot);details.append(sh);colors.append(co)
    for sign in (-1,1):
        sh,co=panel([(sign*x,z) for x,z in CHEEK],eq,sign*.88,.04,.45,.40,1);details.append(sh);colors.append(co)
        axis=cq.Vector(sign,0,0);center=cq.Vector(CX+sign*18.8,2.3,72.7)
        details.extend([cq.Solid.makeCylinder(5.9,2.1,center,axis),cq.Solid.makeCone(5.9,5.1,.85,center+axis*2.1,axis),cq.Solid.makeCylinder(4.45,.5,center+axis*2.95,axis)])
    shell=outer.fuse(*details).clean().cut(inner,opening).clean()
    for sign in (-1,1):
        x0=CX+6.8 if sign>0 else CX-16.0
        shell=shell.cut(cq.Solid.makeBox(9.2,11.0,14.0,cq.Vector(x0,1.4,81.0))).clean()
    shell=shell.cut(cq.Solid.makeCylinder(2.65,6.1,cq.Vector(CX,-14.8,80),cq.Vector(0,0,1))).clean()
    print('solid',shell.isValid(),len(shell.Solids()),shell.Volume(),flush=True)
    assert shell.isValid() and len(shell.Solids())==1 and shell.Volume()>0
    return shell,colors
if __name__=='__main__':
    out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True);s,c=build(sys.argv[1]);(out/'panels.json').write_text(json.dumps(c,indent=2));cq.exporters.export(s,str(out/'Casco_HS08b.step'));cq.exporters.export(s,str(out/'helmet.stl'),tolerance=.018,angularTolerance=.10)
