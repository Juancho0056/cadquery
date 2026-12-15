"""CAD15 first analytic chest shell, assembly mm. Reference section measurements."""
import cadquery as cq
import numpy as np
ROWS=[(26,20,[-34.1,-33.6,-32.1,-30.3,-28.1]),(30,23,[-34,-33.6,-32.8,-30.6,-26.8]),(35,27,[-33.7,-33.2,-32.1,-29.6,-23.7]),(40,28,[-32.7,-32.3,-31.3,-28.8,-22.7]),(44,28,[-31.5,-31.2,-30.4,-28.0,-21.5]),(48,27,[-29.9,-29.9,-29.2,-26.5,-20.8]),(52,25,[-28.4,-28.4,-27.9,-25.8,-19.5]),(55,23,[-27.7,-27.7,-27.0,-24.8,-19.9])]
SEATS=[([-8.886715876866646,-28.186184872024143,43.52931788456913],[-.07297479421910118,-.9501281242151168,.30320162760800534]),([8.886715876866646,-28.18618487202415,43.529317884569124],[.07297479421910107,-.9501281242151154,.3032016276080097])]
def cyl(r,h,p,d):return cq.Solid.makeCylinder(r,h,cq.Vector(*p),cq.Vector(*d))
def build():
    wires=[]
    for z,w,ys in ROWS:
        xs=np.linspace(-w,w,9); yy=ys[:0:-1]+ys
        tt=[2.4,3.1,3.5,3.8,3.8,3.8,3.5,3.1,2.4]
        pts=list(zip(xs,yy))+list(zip(xs[::-1],(np.array(yy)-tt)[::-1]))
        wires.append(cq.Workplane('XY',origin=(0,0,z)).polyline(pts).close().val())
    s=cq.Solid.makeLoft(wires,ruled=True)
    tool=cq.Workplane('XZ').polyline([(-12,57),(-9,53),(-6,51.5),(6,51.5),(9,53),(12,57),(12,62),(-12,62)]).close().extrude(50,both=True).val()
    s=s.cut(tool).clean()
    for p,d in SEATS:
        p=np.array(p);d=np.array(d);boss=cyl(4.7,4.4,p+2.05*d,d)
        if s.intersect(boss).Volume()<=0:raise ValueError('disconnected seat')
        s=s.fuse(boss).clean()
    for p,d in SEATS:
        p=np.array(p);d=np.array(d);s=s.cut(cyl(3.1,3.25,p+1.65*d,d)).clean()
    if not s.isValid() or len(s.Solids())!=1:raise ValueError('invalid chest')
    return s
