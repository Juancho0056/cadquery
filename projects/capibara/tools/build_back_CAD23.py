"""CAD23 integrated dorsal sockets and swept removable fins, assembly mm."""
import numpy as np
import cadquery as cq
from build_back_CAD21 import ROWS, OUTLINE, SEATS, prism, cyl, plate, fitted_plane, mirror
MOUNTS={'L':(-19.,66.,34.),'C':(0.,64.,37.),'R':(19.,66.,34.)}
D=6.2; DEPTH=2.95; GUIDE=(9.,11.); TONGUE=(8.5,10.5); RECESS=1.6; INSERT=1.35

def support(ceiling=False):
    wires=[]
    for z,inner,_ in ROWS:
        x=np.arange(-36,37,4);y=np.array(inner[:0:-1]+inner)
        p=list(zip(x,y-.8))+list(zip(x[::-1],(np.full_like(y,60.) if ceiling else y+1.8)[::-1]))
        wires.append(cq.Workplane('XY',origin=(0,0,z)).polyline(p).close().val())
    return cq.Solid.makeLoft(wires,ruled=True).intersect(prism(OUTLINE)).clean()

def box(x,z,y0,y1,w,h):
    return cq.Solid.makeBox(w,y1-y0,h,cq.Vector(x-w/2,y0,z-h/2))

def back():
    s=support();limit=support(True)
    panels=[([(-6,56),(6,56),(7,51),(6,41),(3,38),(-3,38),(-6,41),(-7,51)],2.),([(-18,34),(-19,37),(-10,39),(0,37),(10,39),(19,37),(18,34),(10,31),(-10,31)],1.1)]
    for p,h in [([(10,58),(19,57),(28,60),(29,54),(24,46),(15,43),(9,49)],1.7), ([(10,44),(15,42),(24,45),(20,36),(16,33),(10,37)],1.1)]:panels.extend([(p,h),(mirror(p),h)])
    for p,h in panels:s=s.fuse(plate(p,fitted_plane(p,h),bevel=.8).intersect(limit)).clean()
    # Preserve the body-facing magnet mouths.
    for p,d in SEATS:
        p=np.array(p);d=np.array(d)
        s=s.fuse(cyl(4.7,4.75,p+2.05*d,d)).clean()
        s=s.cut(cyl(3.1,3.35,p+1.65*d,d)).clean()
    for x,z,y in MOUNTS.values():
        def wire(w,h,c,yy):
            a=[(-w/2+c,-h/2),(w/2-c,-h/2),(w/2,-h/2+c),(w/2,h/2-c),(w/2-c,h/2),(-w/2+c,h/2),(-w/2,h/2-c),(-w/2,-h/2+c)]
            return cq.Wire.makePolygon([cq.Vector(x+xx,yy,z+zz) for xx,zz in a],close=True)
        pad=cq.Solid.makeLoft([wire(15.4,17,2.2,18),wire(15.4,17,2.2,y-2),wire(12.6,14.4,1.1,y)],ruled=True).intersect(limit)
        if s.intersect(pad).Volume()<1:raise ValueError('Disconnected fin mount')
        s=s.fuse(pad).clean()
        s=s.cut(box(x,z,y,60,12.6,14.4)).clean()
        s=s.cut(box(x,z,y-RECESS,y+1,*GUIDE)).clean()
        s=s.cut(cyl(D/2,DEPTH+.4,(x,y-RECESS+.4,z),(0,-1,0))).clean()
    if not s.isValid() or len(s.Solids())!=1:raise ValueError('Back invalid')
    return s

def fin(name):
    x,z,y=MOUNTS[name];sign=0 if name=='C' else (1 if x>0 else -1)
    rows=[(z-5,x,4.0,y+.25,4.5),(z+3,x,5.2,y+.25,4.4),(z+9,x+sign*3,5.8,y+1.4,4.0),(z+17,x+sign*8,5.,y+2.8,3.5),(z+25,x+sign*13,3.4,y+4,2.8),(z+35,x+sign*17,1.,y+5.5,2.2)] if sign else [(z-5,x,4.,y+.25,4.5),(z+3,x,5.2,y+.25,4.4),(z+10,x,5.,y+1.5,3.7),(z+18,x,3.7,y+2.8,3.),(z+25,x,1.2,y+4,2.2)]
    wires=[]
    for zz,xx,w,yy,t in rows:
        c=min(.8,w*.4,t*.3);pts=[(xx-w,yy+c),(xx-w+c,yy),(xx+w-c,yy),(xx+w,yy+c),(xx+w,yy+t-c),(xx+w-c,yy+t),(xx-w+c,yy+t),(xx-w,yy+t-c)]
        wires.append(cq.Workplane('XY',origin=(0,0,zz)).polyline(pts).close().val())
    s=cq.Solid.makeLoft(wires,ruled=True)
    s=s.fuse(box(x,z,y+.15,y+4.75,10.2,12.0),box(x,z,y-INSERT,y+.5,*TONGUE)).clean()
    s=s.cut(cyl(D/2,DEPTH+.4,(x,y-INSERT-.4,z),(0,1,0))).clean()
    if not s.isValid() or len(s.Solids())!=1:raise ValueError('Fin invalid '+name)
    return s

def cap(name):
    x,z,y=MOUNTS[name]
    # Same keyed interface as the fin; a small bevelled red cover.
    def wire(w,h,c,yy):
        a=[(-w/2+c,-h/2),(w/2-c,-h/2),(w/2,-h/2+c),(w/2,h/2-c),(w/2-c,h/2),(-w/2+c,h/2),(-w/2,h/2-c),(-w/2,-h/2+c)]
        return cq.Wire.makePolygon([cq.Vector(x+xx,yy,z+zz) for xx,zz in a],close=True)
    s=cq.Solid.makeLoft([wire(10.8,12.8,1.,y+.25),wire(10.8,12.8,1.,y+2.5),wire(9.5,11.5,.8,y+3.2)],ruled=True)
    s=s.fuse(box(x,z,y-INSERT,y+.5,*TONGUE)).clean()
    s=s.cut(cyl(D/2,DEPTH+.4,(x,y-INSERT-.4,z),(0,1,0))).clean()
    if not s.isValid() or len(s.Solids())!=1:raise ValueError('Cap invalid '+name)
    return s
