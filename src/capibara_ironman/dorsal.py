"""Parametric dorsal B-Rep in millimetres; +Y rear, +Z up."""
import json, sys
from pathlib import Path
import cadquery as cq
import numpy as np
from scipy.interpolate import RegularGridInterpolator
from shapely.geometry import Polygon, Point
from .measure import CX, OUTLINE
MAIN=[(3.5,48.0),(6.6,49.6),(11.3,48.7),(13.8,46.7),(12.3,43.0),(10.7,36.6),(5.5,39.7)]
SIDE=[(14.6,46.1),(17.6,43.3),(18.2,40.0),(16.0,35.0),(14.0,31.5),(12.4,32.5),(13.3,39.5)]
CAP=[(3.5,49.7),(6.7,52.5),(10.1,52.0),(13.0,50.4),(11.8,48.9),(6.5,50.0)]
TIP=[(18.0,43.0),(20.0,41.2),(21.8,37.5),(19.5,37.1),(17.4,40.3)]
LOWER=[(6.4,36.2),(10.6,33.8),(13.0,32.5),(12.0,27.0),(10.0,26.2),(8.9,29.3)]
SPINE=[(-2.0,48.9),(2.0,48.9),(2.8,42.0),(4.3,38.2),(2.7,35.7),(-2.7,35.7),(-4.3,38.2),(-2.8,42.0)]
def wire(points):
    return cq.Wire.makePolygon([cq.Vector(*map(float,p)) for p in points],close=True)
def loft(wires):
    return cq.Solid.makeLoft(wires,ruled=True)
def envelope(xs,zs,ys):
    return loft([wire([(xs[0],-30,z), *[(x,y,z) for x,y in zip(xs,row)], (xs[-1],-30,z)]) for z,row in zip(zs,ys)])
def sample_polygon(p):
    poly=Polygon(p); lo=np.min(p,axis=0); hi=np.max(p,axis=0)
    pts=[tuple(q) for q in p]
    pts.extend((x,z) for x in np.arange(lo[0],hi[0]+.01,.35) for z in np.arange(lo[1],hi[1]+.01,.35) if poly.covers(Point(x,z)))
    return np.array(pts)
def panel(footprint,interpolator,raise_mm,bevel=.62):
    """Planar crown and bevel, from explicit polygon wires, not mesh deformation."""
    p=np.array(footprint,float); samples=sample_polygon(p)
    heights=interpolator(samples[:,::-1]); A=np.c_[samples[:,0]-CX,samples[:,1]-40,np.ones(len(samples))]
    co=np.linalg.lstsq(A,heights,rcond=None)[0];co[2]+=max(0,float(np.max(heights-A@co)))+raise_mm
    def plane(q): return np.c_[q[:,0]-CX,q[:,1]-40,np.ones(len(q))]@co
    center=np.array(Polygon(p).centroid.coords[0]); r=np.linalg.norm(p-center,axis=1).max(); top=center+(p-center)*(1-bevel/r)
    bottom=wire([(x,-15,z) for x,z in p]); shoulder=wire([(x,y-.82,z) for (x,z),y in zip(p,plane(p))]); crown=wire([(x,y,z) for (x,z),y in zip(top,plane(top))]);
    return loft([bottom,shoulder,crown]),co,top
def mirror(p,sign): return [(CX+sign*x,z) for x,z in p]
def build(ref,wall=4.5,diameter=6.8,seat_floor=2.90):
    xs=np.array(ref['x']);zs=np.array(ref['z']);rear=np.array(ref['rear']);
    inner=envelope(xs,zs,rear); outer=envelope(xs,zs,rear+wall)
    outline=cq.Solid.extrudeLinear(wire([(x,-30,z) for x,z in OUTLINE]),[],cq.Vector(0,80,0))
    outer=outer.intersect(outline).clean(); assert outer.isValid()
    ip=RegularGridInterpolator((zs,xs),rear+wall)
    details=[]; crowns=[]
    for side in [-1,1]:
        for name,p,h,b in [('main',MAIN,1.35,.65),('side',SIDE,1.25,.53),('cap',CAP,1.6,.48),('tip',TIP,1.2,.42),('lower',LOWER,.55,.52)]:
            s,co,top=panel(mirror(p,side),ip,h,b);details.append(s);crowns.append((name,side,co,top))
    s,co,top=panel(mirror(SPINE,1),ip,.65,.56);details.append(s);crowns.append(('spine',0,co,top))
    print('CAD base, panels',len(details),flush=True)
    outer=outer.fuse(*details).intersect(outline).clean();print('fused',outer.isValid(),len(outer.Solids()),flush=True)
    shape=outer.cut(inner).clean(); print('hollow',shape.isValid(),len(shape.Solids()),flush=True)
    for name,side,co,top in crowns:
        if name!='cap':continue
        p=np.array(mirror([(6.3,50.35),(9.5,50.35),(9.5,51.05),(6.3,51.05)],side)); y=np.c_[p[:,0]-CX,p[:,1]-40,np.ones(len(p))]@co
        w=wire([(x,d-.55,z) for (x,z),d in zip(p,y)]);tool=cq.Solid.extrudeLinear(w,[],cq.Vector(0,3,0));shape=shape.cut(tool).clean()
    for mag in ref['magnets']:
        c=np.array(mag['center']);n=np.array(mag['normal']);p=c-2*n
        tool=cq.Solid.makeCylinder(diameter/2,seat_floor+2,cq.Vector(*p),cq.Vector(*n));shape=shape.cut(tool).clean()
    assert shape.isValid() and len(shape.Solids())==1 and shape.Volume()>0
    return shape,crowns
if __name__=='__main__':
    ref=json.loads(Path(sys.argv[1]).read_text());part,_=build(ref);out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
    cq.exporters.export(part,str(out/'dorsal.step'));cq.exporters.export(part,str(out/'dorsal.stl'),tolerance=.025,angularTolerance=.12)
    print('VALID',part.Volume(),len(part.Faces()),sum(f.geomType()=='PLANE' for f in part.Faces()),flush=True)
