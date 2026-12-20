"""CAD43 magnetic octagonal platform, assembly millimetres."""
import cadquery as cq
import numpy as np
TOP=-14.56
CENTERS={'L':(-17.4,1.0),'R':(17.4,1.0)}
STEEL_DIAMETER=10.0
STEEL_THICKNESS=1.5
STEEL_SEAT_DIAMETER=10.3
STEEL_SEAT_DEPTH=1.7
MAGNET_SEAT_DIAMETER=6.2
MAGNET_SEAT_DEPTH=2.95
COVER_DIAMETER=8.0
COVER_SEAT_DIAMETER=8.2
COVER_THICKNESS=.8
COVER_SEAT_DEPTH=.9
SOLE_DATUM=-14.55
PLATFORM_MAGNET_DIAMETER=6.10
PLATFORM_MAGNET_DEPTH=2.95

def outline(x,y,c):
    return [(-x+c,-y),(x-c,-y),(x,-y+c),(x,y-c),(x-c,y),(-x+c,y),(-x,y-c),(-x,-y+c)]
def wire(z,x,y,c):return cq.Workplane('XY',origin=(0,0,z)).polyline(outline(x,y,c)).close().val()
def cylinder(x,y,z,r,h):return cq.Solid.makeCylinder(r,h,cq.Vector(x,y,z))
def platform():
    s=cq.Solid.makeLoft([wire(TOP-9,48,43,12),wire(TOP-7,50,45,12),wire(TOP-2,50,45,12),wire(TOP,48,43,12)],ruled=True)
    outer=cq.Workplane('XY',origin=(0,0,TOP-.65)).polyline(outline(45.5,40.5,11)).close().extrude(1.0).val()
    inner=cq.Workplane('XY',origin=(0,0,TOP-.8)).polyline(outline(43.5,38.5,10.5)).close().extrude(1.3).val()
    s=s.cut(outer.cut(inner)).clean()
    for x,y in CENTERS.values():s=s.cut(cylinder(x,y,TOP-PLATFORM_MAGNET_DEPTH,PLATFORM_MAGNET_DIAMETER/2,PLATFORM_MAGNET_DEPTH+1)).clean()
    emblem=cq.Workplane('XY',origin=(0,-32,TOP-.65)).polygon(6,14).extrude(1).val()
    s=s.cut(emblem).clean()
    if not s.isValid() or len(s.Solids())!=1:raise ValueError('Invalid base')
    return s

def cover():
    return cylinder(0,0,0,COVER_DIAMETER/2,COVER_THICKNESS)

def base_colors(v,f):
    q=np.asarray(v)[np.asarray(f)].mean(1);x,y,z=q.T;lab=np.zeros(len(f),np.uint8)
    lab[(z>TOP-1)&((abs(x)>43)|(abs(y)>38))]=1
    lab[(z>TOP-1)&(abs(x)<7.1)&(abs(y+32)<7.1)]=2
    return lab

if __name__=='__main__':
    import json
    from pathlib import Path
    out=Path(__file__).resolve().parent.parent/'generated'/'CAD43'
    out.mkdir(parents=True,exist_ok=True)
    s=platform()
    cq.exporters.export(s,str(out/'Plataforma_CAD43.step'))
    cq.exporters.export(s,str(out/'Plataforma_CAD43.stl'),tolerance=.01,angularTolerance=.1)
    report=dict(revision='CAD43',baseline='CAD33',diameter_mm=PLATFORM_MAGNET_DIAMETER,depth_mm=PLATFORM_MAGNET_DEPTH,centers=CENTERS,valid=s.isValid(),volume_mm3=s.Volume(),physical_approval=False)
    (out/'audit.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps(report,indent=2))
