"""CAD16 rear shell; millimetres in nominal assembly coordinates."""
import cadquery as cq
import numpy as np
ROWS=[(29,14,[32.4,33.8,34.5,34.4,33.4]),(33,17,[33,34.3,34.9,34.2,32.4]),(38,20,[33.6,34.5,34.7,33.3,30.2]),(44,22.5,[33.3,33.8,33.4,31.2,26.2]),(48,24,[32.6,32.8,31.9,28.8,24]),(52,26,[31.6,31.4,29.7,25.5,23.5]),(56,30,[30.4,29.6,27.2,24.5,23.5]),(60,30,[29.2,28,25,24,23.5]),(64,29,[28.3,27.1,24.5,24,23.5]),(68,23,[27.5,26.8,24.8,24,23.5]),(72,23,[27.1,26.3,24.5,24,23.5]),(75,18,[26.9,26.4,24.9,24,23.5]),(78,11,[26.6,26.4,25.9,25,23.5])]
SEATS=[([-7.001393535443729,30.329906048572948,44.60992778433336],[.0008510793401707026,.9712083129474584,.23823032662889185]),([6.998974659694022,30.334590499268526,44.61057127877218],[.000627962033931248,.9711416262515883,.23850271995326247])]
def cyl(r,h,p,d):return cq.Solid.makeCylinder(r,h,cq.Vector(*p),cq.Vector(*d))
def build():
    wires=[]
    for z,w,ys in ROWS:
        xs=np.linspace(-w,w,9);yy=ys[:0:-1]+ys;tt=[2.4,3.0,3.5,3.8,3.8,3.8,3.5,3.0,2.4]
        pts=list(zip(xs,yy))+list(zip(xs[::-1],(np.array(yy)+tt)[::-1]))
        wires.append(cq.Workplane('XY',origin=(0,0,z)).polyline(pts).close().val())
    s=cq.Solid.makeLoft(wires,ruled=True)
    for p,d in SEATS:
        p=np.array(p);d=np.array(d);boss=cyl(4.7,4.75,p+2.05*d,d)
        if s.intersect(boss).Volume()<=0:raise ValueError('disconnected seat')
        s=s.fuse(boss).clean()
    for p,d in SEATS:
        p=np.array(p);d=np.array(d);s=s.cut(cyl(3.1,3.35,p+1.65*d,d)).clean()
    if not s.isValid() or len(s.Solids())!=1:raise ValueError('invalid back')
    return s
