"""CAD25 bicolor layered fins and refined dorsal spine; unchanged interfaces."""
import numpy as np
import cadquery as cq
from build_back_CAD21 import ROWS, OUTLINE, SEATS, prism, cyl, plate, fitted_plane, mirror
MOUNTS={'L':(-19.,66.,34.),'C':(0.,64.,37.),'R':(19.,66.,34.)}
D=6.2; DEPTH=2.95; GUIDE=(9.,11.); TONGUE=(8.5,10.5); RECESS=1.6; INSERT=1.35

PANELS={
 'spine':([(-6,56),(6,56),(7,51),(6,41),(3,38),(-3,38),(-6,41),(-7,51)],2.6),
 'lumbar':([(-18,34),(-19,37),(-10,39),(0,37),(10,39),(19,37),(18,34),(10,31),(-10,31)],1.1),
 'wing':([(10,58),(19,57),(28,60),(29,54),(24,46),(15,43),(9,49)],1.7),
 'flank':([(10,44),(15,42),(24,45),(20,36),(16,33),(10,37)],1.1),
}
for n in ('wing','flank'):
    p,h=PANELS[n];PANELS[n+'_L']=(mirror(p),h)
def panel_plane(name):return fitted_plane(*PANELS[name])
VENTS=[('spine',[(-3.5,z),(3.5,z),(3.5,z-1.1),(-3.5,z-1.1)],.85) for z in (53,50,47,44)]
for z in (40.8,38.3):
    p=[(15.0,z-.65),(19.7,z+1.2),(19.4,z+.2),(15,z-1.65)]
    VENTS.extend([('flank',p,.65),('flank_L',mirror(p),.65)])
wing_gold=[(13,50),(25,55.8),(25,53.8),(16,49),(14.6,46.8),(13,47.7)]
ACCENTS=[('wing',wing_gold),('wing_L',mirror(wing_gold)),('lumbar',[(-4,35.2),(4,35.2),(3.8,33.8),(-3.8,33.8)])]
def fin_rows(name):
    x,z,y=MOUNTS[name];sign=0 if name=='C' else (1 if x>0 else -1)
    if sign:
        return [(z-5,x,4.,y+.25,4.5),(z+3,x,5.2,y+.25,4.4),(z+9,x+sign*5,6.8,y+1.4,4.),(z+16,x+sign*13,7.1,y+2.8,3.6),(z+22,x+sign*20,5.4,y+4,3.),(z+27,x+sign*25,2.5,y+5,2.5),(z+28,x+sign*25.6,1.6,y+5.3,2.2)]
    return [(z-5,x,4.,y+.25,4.5),(z+3,x,5.2,y+.25,4.4),(z+9,x,5.8,y+1.5,3.8),(z+14,x,4.8,y+2.6,3.1),(z+18,x,2.3,y+3.3,2.6),(z+19,x,1.8,y+3.6,2.3)]
def fin_details(name):
    rows=fin_rows(name)
    return [(xx,zz,yy+t) for zz,xx,w,yy,t in ([rows[2],rows[3]] if name!='C' else [rows[2]])]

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
    for p,h in PANELS.values():s=s.fuse(plate(p,fitted_plane(p,h),bevel=.8).intersect(limit)).clean()
    for name,p,depth in VENTS:
        s=s.cut(plate(p,panel_plane(name),low=-depth,high=2,bevel=.35,inset=0)).clean()
    for name,p in ACCENTS:
        part=plate(p,panel_plane(name),low=-.35,high=.65,bevel=.3,inset=.12).intersect(limit)
        if s.intersect(part).Volume()<.01:raise ValueError('Disconnected gold accent '+name)
        s=s.fuse(part).clean()
    for p,d in SEATS:
        p=np.array(p);d=np.array(d)
        s=s.fuse(cyl(4.7,4.75,p+2.05*d,d)).clean()
        s=s.cut(cyl(3.1,3.35,p+1.65*d,d)).clean()
    for x,z,y in MOUNTS.values():
        def wire(w,h,c,yy):
            a=[(-w/2+c,-h/2),(w/2-c,-h/2),(w/2,-h/2+c),(w/2,h/2-c),(w/2-c,h/2),(-w/2+c,h/2),(-w/2,h/2-c),(-w/2,-h/2+c)]
            return cq.Wire.makePolygon([cq.Vector(x+xx,yy,z+zz) for xx,zz in a],close=True)
        pad=cq.Solid.makeLoft([wire(15.4,17,2.2,18),wire(15.4,17,3.0,y-2),wire(12.6,14.4,1.1,y)],ruled=True).intersect(limit)
        if s.intersect(pad).Volume()<1:raise ValueError('Disconnected fin mount')
        s=s.fuse(pad).clean()
        s=s.cut(box(x,z,y,60,12.6,14.4)).clean()
        s=s.cut(box(x,z,y-RECESS,y+1,*GUIDE)).clean()
        s=s.cut(cyl(D/2,DEPTH+.4,(x,y-RECESS+.4,z),(0,-1,0))).clean()
    if not s.isValid() or len(s.Solids())!=1:raise ValueError('Back invalid')
    return s

def root(name):
    x,z,y=MOUNTS[name]
    def wire(w0,w1,h,c,yy):
        a=[(-w0/2+c,-h/2),(w0/2-c,-h/2),(w0/2,-h/2+c),(w1/2,h/2-c),(w1/2-c,h/2),(-w1/2+c,h/2),(-w1/2,h/2-c),(-w0/2,-h/2+c)]
        return cq.Wire.makePolygon([cq.Vector(x+xx,yy,z+zz) for xx,zz in a],close=True)
    return cq.Solid.makeLoft([wire(10.2,9.5,12.,.65,y+.15),wire(10.2,9.5,12.,.65,y+3.4),wire(8.8,8.3,10.5,.55,y+4.75)],ruled=True)

def panel_rows(name):
    rows=fin_rows(name)
    q=[tuple(a+(b-a)*.38 for a,b in zip(rows[1],rows[2]))]
    q.extend(rows[2:-1])
    return q

def fin_panel(name):
    wires=[]
    rows=panel_rows(name)
    for i,(zz,xx,w,yy,t) in enumerate(rows):
        half=w*(.42 if i==0 or i==len(rows)-1 else .61)
        top=yy+t
        pts=[(xx-half,top-.85),(xx+half,top-.85),(xx+half,top-.20),(xx+half*.72,top+.45),(xx-half*.72,top+.45),(xx-half,top-.20)]
        wires.append(cq.Workplane('XY',origin=(0,0,zz)).polyline(pts).close().val())
    return cq.Solid.makeLoft(wires,ruled=True)

def fin(name):
    x,z,y=MOUNTS[name];sign=0 if name=='C' else (1 if x>0 else -1)
    rows=fin_rows(name)
    wires=[]
    for zz,xx,w,yy,t in rows:
        c=min(.8,w*.4,t*.3);pts=[(xx-w,yy+c),(xx-w+c,yy),(xx+w-c,yy),(xx+w,yy+c),(xx+w,yy+t-c),(xx+w-c,yy+t-.5),(xx+w*.28,yy+t),(xx-w*.28,yy+t),(xx-w+c,yy+t-.5),(xx-w,yy+t-c)]
        wires.append(cq.Workplane('XY',origin=(0,0,zz)).polyline(pts).close().val())
    s=cq.Solid.makeLoft(wires,ruled=True)
    s=s.fuse(root(name),box(x,z,y-INSERT,y+.5,*TONGUE)).clean()
    s=s.cut(cyl(D/2,DEPTH+.4,(x,y-INSERT-.4,z),(0,1,0))).clean()
    panel=fin_panel(name)
    if s.intersect(panel).Volume()<.01:raise ValueError('Disconnected fin panel')
    s=s.fuse(panel).clean()
    for xx,zz,yy in fin_details(name):
        boss=cyl(1.8,1.45,(xx,yy-.65,zz),(0,1,0))
        if s.intersect(boss).Volume()<.01:raise ValueError('Disconnected fin detail')
        s=s.fuse(boss).clean()
        s=s.cut(cyl(1.1,.7,(xx,yy+.9,zz),(0,-1,0))).clean()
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
