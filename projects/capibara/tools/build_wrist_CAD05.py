#!/usr/bin/env python3
"""Independent CAD wrist prototype CAD05. All coordinates in assembly mm."""
import argparse, hashlib, json
from pathlib import Path
import cadquery as cq
import numpy as np

P={'seat_r':3.1,'seat_depth':2.95,'base_r':5.7,'base_bore_r':3.1,'base_depth':2.95,'base_slope':.175,'side_panel_y_mm':1.9}

def wire(points,z):
    return cq.Workplane('XY',origin=(0,0,z)).polyline(points).close().val()
def loft(sections):
    return cq.Solid.makeLoft([wire(p,z) for z,p in sections],ruled=True)
def prism_xz(points):
    return cq.Workplane('XZ').polyline(points).close().extrude(30,both=True).val()
def cyl(r,h,origin,d):
    return cq.Solid.makeCylinder(r,h,cq.Vector(*origin),cq.Vector(*d))
def cone(r1,r2,h,origin,d):
    return cq.Solid.makeCone(r1,r2,h,cq.Vector(*origin),cq.Vector(*d))


def side_panel(sign):
    # Asymmetric clearance envelopes, measured in assembly coordinates.
    if sign==1:
        inner=[(-52.3,8.6),(-50.5,10.35),(-48,11.1),(-44,11.15),(-41,11.05),(-38.2,10.0)]
    elif sign==-1:
        inner=[(-52.3,8.6),(-50.5,10.5),(-48,12.05),(-44,12.85),(-41,11.5),(-38.2,10.4)]
    else:raise ValueError('Invalid side')
    def section(z,shift):
        p=[(x,sign*(y+shift)) for x,y in inner]
        q=[(x,sign*(y+P['side_panel_y_mm']+shift)) for x,y in inner[::-1]]
        return (z,p+q)
    w=loft([section(34.7,-1.8),section(37.7,0),section(51.0,0)])
    return w.cut(prism_xz([(-60,52.6),(-35,37.6),(-25,37.6),(-25,65),(-60,65)]))

def build():
    # Explicit planar panels and bevel strips. No reference mesh imported.
    outline=[(-58,-4.8),(-57.6,-5.3),(-55.5,-5.8),(-54.3,-8.8),(-51.1,-11.1),(-46,-11.6),(-42,-11.6),(-37.4,-8.8),(-36.4,-6.2),(-36.4,6.2),(-37.4,8.6),(-41.3,10.9),(-49.5,10.9),(-53.4,8.1),(-55.0,5.8),(-57.6,5.3),(-58,4.8)]
    center=np.array([-47.,-.3]);pts=np.asarray(outline)
    def scaled(s):return (center+(pts-center)*s).tolist()
    outer=loft([(26,scaled(.89)),(31,outline),(50.7,outline),(51.4,scaled(.94))])
    outer=outer.cut(prism_xz([(-70,15),(-25,15),(-25,28.75-.175*24),(-70,28.75-.175*(-21))]))
    outer=outer.cut(prism_xz([(-54,51.4),(-25,51.4-.75*29),(-25,65),(-54,65)]))
    def cavity(x0,half):
        return [(x0,-half+2),(x0+2,-half),(-29,-half),(-29,half),(x0+2,half),(x0,half-2)]
    inner=loft([(30.1,cavity(-47.4,5.2)),(32.5,cavity(-49.2,7.5)),(39,cavity(-50.4,8.8)),(46,cavity(-51.4,8.9)),(53,cavity(-51.9,8.9))])
    # Relief determined from sections of the adjacent gold union.
    relief=prism_xz([(-35,37.0),(-49.8,38.6),(-50.55,39.4),(-50.7,46.0),(-52.0,53),(-25,53),(-25,37.0)])
    s=outer.cut(inner,relief)
    upper=cyl(4.45,8.7,(-44.5,-7.5,29.8),(0,0,1))
    s=s.fuse(upper)
    lateral=cyl(4.4,3.0,(-58.15,-.5,35.5),(1,0,0)).fuse(cone(4.1,4.4,.3,(-58.45,-.5,35.5),(1,0,0)))
    s=s.fuse(lateral)
    # Independent analytic tilted connector and key.
    a=P['base_slope'];normal=cq.Vector(a,0,1).normalized()
    xd=cq.Vector(1,0,-a).normalized();origin=cq.Vector(-49,0,25.15)
    plane=cq.Plane(origin=origin,xDir=xd,normal=normal)
    base=cq.Workplane(plane).circle(P['base_r']).extrude(3.65).val()
    key=cq.Workplane(plane).center(4.1,0).rect(8.0,7.0).extrude(3.65).val()
    s=s.fuse(base,key)
    # Both magnetic mouths are fixed to the original documented axes.
    s=s.cut(cyl(P['seat_r'],P['seat_depth']+.5,(-58.95,-.5,35.5),(1,0,0)))
    s=s.cut(cone(3.35,3.1,.25,(-58.45,-.5,35.5),(1,0,0)))
    s=s.cut(cyl(P['seat_r'],P['seat_depth']+.5,(-44.5,-7.5,39),(0,0,-1)))
    s=s.cut(cone(3.35,3.1,.25,(-44.5,-7.5,38.5),(0,0,-1)))
    bore=cq.Workplane(plane).workplane(offset=-.5).circle(P['base_bore_r']).extrude(P['base_depth']+.5).val()
    slot=cq.Workplane(plane).workplane(offset=-.5).center(5.76,0).rect(2.48,4.1).extrude(1.95).val()
    s=s.cut(bore,slot).clean()
    for sign in (1,-1):
        panel=side_panel(sign)
        if s.intersect(panel).Volume()<=0:raise ValueError('Disconnected side panel')
        s=s.fuse(panel).clean()
    if len(s.Solids())!=1 or not s.isValid() or s.Volume()<=0:
        raise ValueError('CAD solid invalid')
    return s

def main(out):
    import trimesh
    s=build()
    out.mkdir(parents=True,exist_ok=False)
    step=out/'Muneca_L_CAD05.step';stl=out/'Muneca_L_CAD05.stl'
    cq.exporters.export(s,str(step))
    cq.exporters.export(s,str(stl),tolerance=.045,angularTolerance=.12)
    m=trimesh.load(str(stl),force='mesh')
    if not m.is_watertight or not m.is_winding_consistent or m.volume<=0:
        raise ValueError('Invalid tessellation')
    asset=out/'Muneca_L_CAD05.npz'
    np.savez_compressed(asset,vertices=np.asarray(m.vertices),faces=np.asarray(m.faces))
    bb=s.BoundingBox()
    info={'revision':'CAD05','status':'VISUAL ONLY; base fit pending','cadquery_version':cq.__version__,'solid_valid':s.isValid(),'solid_count':len(s.Solids()),'cad_faces':len(s.Faces()),'volume_mm3':s.Volume(),'vertices':len(m.vertices),'triangles':len(m.faces),'bounds_mm':[[bb.xmin,bb.ymin,bb.zmin],[bb.xmax,bb.ymax,bb.zmax]],'parameters':P,'asset_sha256':hashlib.sha256(asset.read_bytes()).hexdigest()}
    (out/'manifest.json').write_text(json.dumps(info,indent=2),encoding='utf-8')
    print(json.dumps(info,indent=2))

if __name__=='__main__':
    project=Path(__file__).resolve().parent.parent
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,default=project/'generated'/'CAD05_wrist_only')
    main(parser.parse_args().output)
