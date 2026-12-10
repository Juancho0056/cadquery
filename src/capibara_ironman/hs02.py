"""HS02: raised planar plates and four recessed slots, millimetres."""
import json, sys
from pathlib import Path
import cadquery as cq
import numpy as np
from scipy.interpolate import RegularGridInterpolator
from shapely.geometry import Polygon
from .dorsal import MAIN, SIDE, CAP, TIP, LOWER, SPINE, wire, envelope, panel, mirror
from .measure import CX, OUTLINE

def build(ref,wall=4.5,diameter=6.8,seat_floor=2.90):
    xs=np.array(ref['x']);zs=np.array(ref['z']);rear=np.array(ref['rear']);
    inner=envelope(xs,zs,rear); outer=envelope(xs,zs,rear+wall)
    outline=cq.Solid.extrudeLinear(wire([(x,-30,z) for x,z in OUTLINE]),[],cq.Vector(0,80,0))
    outer=outer.intersect(outline).clean(); assert outer.isValid()
    ip=RegularGridInterpolator((zs,xs),rear+wall)
    details=[]; crowns=[]
    for side in [-1,1]:
        for name,p,h,b in [('main',MAIN,2.05,.65),('side',SIDE,1.75,.53),('cap',CAP,2.45,.48),('tip',TIP,2.05,.42),('lower',LOWER,.20,.52)]:
            s,co,top=panel(mirror(p,side),ip,h,b);details.append(s);crowns.append((name,side,co,top))
    s,co,top=panel(mirror(SPINE,1),ip,.65,.56);details.append(s);crowns.append(('spine',0,co,top))
    print('CAD base, panels',len(details),flush=True)
    outer=outer.fuse(*details).intersect(outline).clean();print('fused',outer.isValid(),len(outer.Solids()),flush=True)
    shape=outer.cut(inner).clean(); print('hollow',shape.isValid(),len(shape.Solids()),flush=True)
    for name,side,co,top in crowns:
        if name not in ('cap','tip'):continue
        width,height,angle,depth=(3.35,1.05,-12.,.85) if name=='cap' else (1.95,.92,-54.,.75)
        theta=np.deg2rad(angle*side);rot=np.array([[np.cos(theta),-np.sin(theta)],[np.sin(theta),np.cos(theta)]])
        crown=Polygon(top);center=np.array(crown.centroid.coords[0]);p=np.array([[-width/2,-height/2],[width/2,-height/2],[width/2,height/2],[-width/2,height/2]])@rot.T+center
        assert crown.buffer(-.18).covers(Polygon(p)), (name,side,p,top)
        y=np.c_[p[:,0]-CX,p[:,1]-40,np.ones(len(p))]@co
        tool=cq.Solid.extrudeLinear(wire([(x,d-depth,z) for (x,z),d in zip(p,y)]),[],cq.Vector(0,depth+3,0))
        before=shape.Volume();shape=shape.cut(tool).clean();removed=before-shape.Volume();expected=width*height*depth
        print('SLOT',name,side,removed,expected,flush=True)
        assert .94*expected<=removed<=1.06*expected
    for mag in ref['magnets']:
        c=np.array(mag['center']);n=np.array(mag['normal']);p=c-2*n
        tool=cq.Solid.makeCylinder(diameter/2,seat_floor+2,cq.Vector(*p),cq.Vector(*n));shape=shape.cut(tool).clean()
    assert shape.isValid() and len(shape.Solids())==1 and shape.Volume()>0
    return shape,crowns
if __name__=='__main__':
    ref=json.loads(Path(sys.argv[1]).read_text());part,_=build(ref);out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
    cq.exporters.export(part,str(out/'dorsal.step'));cq.exporters.export(part,str(out/'dorsal.stl'),tolerance=.025,angularTolerance=.12)
    print('VALID',part.Volume(),len(part.Faces()),sum(f.geomType()=='PLANE' for f in part.Faces()),flush=True)
