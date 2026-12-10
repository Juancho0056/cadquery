"""HS07 fixed front breastplate. Local frame +Y outward (reflected to assembly -Y)."""
import json,sys
from pathlib import Path
import numpy as np
import cadquery as cq
from scipy.spatial import ConvexHull
from scipy.interpolate import RegularGridInterpolator
from shapely.geometry import Polygon,Point
from .measure import CX,read_objects,locator,rear
from .dorsal import wire,envelope,sample_polygon
from .validate import intersections
RIGHT=[(0,49.8),(4.8,49.8),(7.8,52.0),(12.2,51.2),(16.4,47.9),(20.2,43.1),(21.7,39.1),(18.5,35.0),(18.1,29.4),(15.8,25.25),(9.0,25.25),(0,25.25)]
OUTLINE=[(CX+x,z) for x,z in RIGHT]+[(CX-x,z) for x,z in RIGHT[-2:0:-1]]
XS=[0,7,14,20,25]
STATIONS=[(24,[23.8,23.2,20.3,15.5,10.5]),(34,[22.8,22.1,19.7,14.2,9.2]),(44,[20.5,19.8,16.9,11.0,7.0]),(54,[20.0,19.0,15.0,9.0,5.0])]
PECT=[(4.4,47.7),(8.0,50.6),(12.0,49.6),(16.0,46.5),(18.6,42.7),(13.8,40.3),(7.2,41.2)]
RIB=[(8.0,39.8),(14.0,38.8),(18.2,41.0),(17.7,35.9),(14.2,33.4),(9.0,34.8)]
SIDE=[(9.3,33.2),(14.4,31.8),(17.0,33.6),(16.3,29.2),(13.4,26.8),(9.3,27.2)]
GOLD=[(14.4,30.6),(17.0,32.2),(16.2,28.8),(14.1,27.5),(12.6,28.0)]
ABS=[(-7.7,34.1),(7.7,34.1),(8.3,30.5),(6.7,28.7),(-6.7,28.7),(-8.3,30.5)]
ABS2=[(-6.7,27.9),(6.7,27.9),(7.5,26.0),(-7.5,26.0)]
def measure(source):
    objs=read_objects(source); ls=[locator(v*np.array([1,-1,1]),f[:,::-1]) for i,(v,f) in objs.items() if i in (2,4,7,8)]
    xs=np.arange(-25,25.01,2.5)+CX;zs=np.arange(24,54.01,2.);vals=np.array([[rear(ls,x,z) for x in xs] for z in zs])
    for row in vals:
        ok=np.isfinite(row);row[:]=np.interp(xs,xs[ok],row[ok])
    vals=np.maximum(vals,vals[:,::-1]);ip=RegularGridInterpolator((zs,xs),vals);poly=Polygon(OUTLINE)
    for z in np.arange(25.25,52.01,.35):
        for x in np.arange(-21.7,21.71,.35)+CX:
            if not poly.covers(Point(x,z)):continue
            y=rear(ls,x,z)
            if not np.isfinite(y):continue
            iz=np.searchsorted(zs,z)-1;ix=np.searchsorted(xs,x)-1;delta=max(0,y-float(ip((z,x))))
            if delta:vals[iz:iz+2,ix:ix+2]+=delta
    vals=np.maximum(vals,vals[:,::-1])+.48
    mags=[];torso=locator(*objs[4]);direction=np.array([0.,1.,0.])
    for x in (CX-9.4,CX+9.4):
        z=34.5;y=rear(ls,x,z);dx=(rear(ls,x+.1,z)-rear(ls,x-.1,z))/.2;dz=(rear(ls,x,z+.1)-rear(ls,x,z-.1))/.2;n=np.array([-dx,1,-dz]);n/=np.linalg.norm(n)
        h=intersections(torso,np.array([x,0,z]),direction);assert len(h)>=4 and h[1]<0
        mags.append(dict(center=[x,y,z],normal=n.tolist(),torso_wall_y_mm=h[1]-h[0],torso_slot_y_mm=h[2]-h[1]))
    return dict(x=xs.tolist(),z=zs.tolist(),front=vals.tolist(),magnets=mags)
def hull_solid():
    pts=[]
    for z,ys in STATIONS:
        for x,y in zip(XS,ys):
            for sign in ([1] if x==0 else [-1,1]):pts.append((CX+sign*x,y,z))
        for x in (-25,25):pts.append((CX+x,-30,z))
    pts=np.array(pts);h=ConvexHull(pts);faces=[]
    for tri,eq in zip(h.simplices,h.equations):
        p=pts[tri]
        if np.dot(np.cross(p[1]-p[0],p[2]-p[0]),eq[:3])<0:p=p[::-1]
        faces.append(cq.Face.makeFromWires(wire(p)))
    s=cq.Solid.makeSolid(cq.Shell.makeShell(faces)).clean();assert s.isValid();return s,h.equations
def hull_y(p,eq):
    e=eq[eq[:,1]>1e-8];return np.min(-(p[:,0,None]*e[:,0]+p[:,1,None]*e[:,2]+e[:,3])/e[:,1],axis=1)
def plate(p,eq,slope,rise,b,slot=0,plane=None):
    p=np.array(p,float);poly=Polygon(p);assert poly.is_valid
    a,d=slope;s=sample_polygon(p);c=float(np.max(hull_y(s,eq)-a*(s[:,0]-CX)-d*(s[:,1]-40)))+rise if plane is None else plane
    co=np.array([a,d,c]);q=np.array(poly.buffer(-b,join_style=2).exterior.coords[:-1]);assert len(q)==len(p),(p,q)
    if Polygon(p).exterior.is_ccw!=Polygon(q).exterior.is_ccw:q=q[::-1]
    q=np.roll(q,-np.argmin(np.linalg.norm(q-p[0],axis=1)),axis=0)
    def top(v):return np.c_[v[:,0]-CX,v[:,1]-40,np.ones(len(v))]@co
    rings=[wire([(x,-15,z) for x,z in p]),wire([(x,y-.60,z) for (x,z),y in zip(p,top(p))]),wire([(x,y,z) for (x,z),y in zip(q,top(q))])]
    shape=cq.Solid.makeLoft(rings,ruled=True).clean();assert shape.isValid();return shape,dict(footprint=p.tolist(),crown=q.tolist(),plane=co.tolist(),slot=slot)
def hexagon(r,z=42.2):return [(CX+r*np.cos(t),z+r*np.sin(t)) for t in np.arange(6)*np.pi/3]
def build(ref):
    base,eq=hull_solid();clip=cq.Solid.extrudeLinear(wire([(x,-30,z) for x,z in OUTLINE]),[],cq.Vector(0,85,0));base=base.intersect(clip).clean();inner=envelope(np.array(ref['x']),np.array(ref['z']),np.array(ref['front']))
    details=[];colors=[]
    def add(p,slope,rise,b,slot=0,plane=None):
        s,info=plate(p,eq,slope,rise,b,slot,plane);details.append(s);colors.append(info);return info
    for sign in (-1,1):
        for p,a,d,r,b,slot in [(PECT,-.46,-.22,1.35,.50,0),(RIB,-.54,-.18,1.05,.46,0),(SIDE,-.48,-.10,.65,.35,0),(GOLD,-.55,-.12,1.35,.28,1)]:
            add([(CX+sign*x,z) for x,z in p],(sign*a,d),r,b,slot)
    for p,r,b in [(ABS,1.0,.42),(ABS2,.60,.26)]:add([(CX+x,z) for x,z in p],(0,-.18),r,b)
    outer=add(hexagon(7.25),(0,-.18),2.0,.55);c=outer['plane'][2]
    add(hexagon(5.55),(0,-.18),0,.40,5,plane=c+.48)
    add(hexagon(3.85),(0,-.18),0,.32,6,plane=c+.82)
    shape=base.fuse(*details).intersect(clip).clean().cut(inner).clean()
    for mag in ref['magnets']:
        c=np.array(mag['center']);n=np.array(mag['normal']);shape=shape.cut(cq.Solid.makeCylinder(3.4,4.9,cq.Vector(*(c-2*n)),cq.Vector(*n))).clean()
    assert shape.isValid() and len(shape.Solids())==1 and shape.Volume()>0
    return shape,colors
if __name__=='__main__':
    source=sys.argv[1];out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True);ref=measure(source);(out/'front_reference.json').write_text(json.dumps(ref,indent=2));s,col=build(ref);cq.exporters.export(s,str(out/'front_local.step'));cq.exporters.export(s,str(out/'front_local.stl'),tolerance=.018,angularTolerance=.1);(out/'panels.json').write_text(json.dumps(col,indent=2));print('VALID',s.Volume(),len(s.Faces()),sum(f.geomType()=='PLANE' for f in s.Faces()),flush=True)
