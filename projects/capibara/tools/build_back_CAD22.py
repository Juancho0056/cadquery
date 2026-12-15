"""CAD22 dorsal fit and three keyed removable fins, assembly mm."""
import numpy as np
import cadquery as cq
from build_back_CAD21 import build as previous, ROWS, OUTLINE, SEATS, prism, cyl
MOUNTS={'L':(-15.,65.,40.),'C':(0.,64.,40.),'R':(15.,65.,40.)}
D=6.2; DEPTH=2.95; GUIDE=(9.,11.); TONGUE=(8.5,10.5); RECESS=1.6; INSERT=1.35

def support():
    wires=[]
    for z,inner,_ in ROWS:
        x=np.arange(-36,37,4);y=np.array(inner[:0:-1]+inner)
        p=list(zip(x,y-.8))+list(zip(x[::-1],(y+.25)[::-1]))
        wires.append(cq.Workplane('XY',origin=(0,0,z)).polyline(p).close().val())
    return cq.Solid.makeLoft(wires,ruled=True).intersect(prism(OUTLINE)).clean()

def box(x,z,y0,y1,w,h):
    return cq.Solid.makeBox(w,y1-y0,h,cq.Vector(x-w/2,y0,z-h/2))

def back():
    s,_=previous();s=s.fuse(support()).clean()
    # Preserve the original body-facing magnet mouths and reopen after adding support.
    for p,d in SEATS:
        p=np.array(p);d=np.array(d)
        s=s.fuse(cyl(4.7,4.75,p+2.05*d,d)).clean()
        s=s.cut(cyl(3.1,3.35,p+1.65*d,d)).clean()
    for x,z,y in MOUNTS.values():
        pad=box(x,z,y-9,y,12.4,14.4)
        if s.intersect(pad).Volume()<1:raise ValueError('Disconnected fin mount')
        s=s.fuse(pad).clean()
        s=s.cut(box(x,z,y-RECESS,y+1,*GUIDE)).clean()
        s=s.cut(cyl(D/2,DEPTH+.4,(x,y-RECESS+.4,z),(0,-1,0))).clean()
    if not s.isValid() or len(s.Solids())!=1:raise ValueError('Back invalid')
    return s

def fin(name):
    x,z,y=MOUNTS[name];sign=0 if name=='C' else (1 if x>0 else -1)
    rows=[(z-5,x,4.0,y+.25,3.8),(z+3,x,4.8,y+.45,3.6),(z+12,x+sign*5,5.4,y+1.5,3.4),(z+24,x+sign*12,4.4,y+3,3.1),(z+36,x+sign*17,2.5,y+5,2.6),(z+42,x+sign*18,.65,y+6,2.)]
    wires=[]
    for zz,xx,w,yy,t in rows:
        c=min(.65,w*.35);pts=[(xx-w,yy+c),(xx-w+c,yy),(xx+w-c,yy),(xx+w,yy+c),(xx+w,yy+t-c),(xx+w-c,yy+t),(xx-w+c,yy+t),(xx-w,yy+t-c)]
        wires.append(cq.Workplane('XY',origin=(0,0,zz)).polyline(pts).close().val())
    s=cq.Solid.makeLoft(wires,ruled=True)
    s=s.fuse(box(x,z,y+.15,y+4.25,10.2,12.0),box(x,z,y-INSERT,y+.5,*TONGUE)).clean()
    s=s.cut(cyl(D/2,DEPTH+.4,(x,y-INSERT-.4,z),(0,1,0))).clean()
    if not s.isValid() or len(s.Solids())!=1:raise ValueError('Fin invalid '+name)
    return s
