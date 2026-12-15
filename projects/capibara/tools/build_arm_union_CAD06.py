#!/usr/bin/env python3
"""CAD06: third magnet seat, raised exterior band and body entry. CAD05 wrist unchanged."""
import argparse, hashlib, json
from pathlib import Path
import cadquery as cq
import numpy as np
from build_wrist_CAD05 import build as build_wrist
P={'bore_radius':3.1,'depth':2.95,'lower_mouth':(-44.5,-7.5,38.7),'upper_mouth':(-37.,-3.5,60.5),'collar_radius':4.35}
def loft(sections):
    return cq.Solid.makeLoft([cq.Workplane('XY',origin=(0,0,z)).polyline(p).close().val() for z,p in sections],ruled=True)
def cyl(r,h,o,d):
    return cq.Solid.makeCylinder(r,h,cq.Vector(*o),cq.Vector(*d))
def outline(xmin,xmax,ymin,ymax,ch=1.2):
    return [(xmin,ymin+ch),(xmin+ch,ymin),(xmax-ch,ymin),(xmax,ymin+ch),(xmax,ymax-ch),(xmax-ch,ymax),(xmin+ch,ymax),(xmin,ymax-ch)]
def build_previous_union():
    sections=[(40.9,outline(-44,-35.1,-9.4,9.6)),(43,outline(-48.7,-34.1,-11.0,10.3)),(46,outline(-48.9,-33.5,-10.7,10.3)),(49,outline(-47.8,-33.0,-9.4,10.1)),(53,outline(-46.5,-32.5,-8.8,9.9)),(56.7,outline(-45.4,-32.0,-8.5,9.8)),(57.5,outline(-44.7,-32.4,-8.0,9.1)),(58.4,outline(-41.0,-32.8,-7.6,7.9))]
    s=loft(sections)
    def relief(z,x,y,rx,ry):
        return cq.Workplane('XY',origin=(x,y,z)).ellipse(rx,ry).val()
    cut=cq.Solid.makeLoft([relief(*a) for a in [(39,-33,1,8.4,6.8),(43,-33,1,9.2,7.0),(46,-31,1,10,7.3),(49,-29,1,10,7.1),(53,-28,1,9.0,7.0),(57,-28,1,8,6.0),(61,-28,1,8,6)]],ruled=True)
    s=s.cut(cut)
    s=s.cut(cq.Workplane('XY').box(10,10,5.0,centered=(False,False,False)).translate((-35.6,-16.7,52.0)).val())
    s=s.fuse(cyl(P['collar_radius'],5.5,P['lower_mouth'],(0,0,1)),cyl(P['collar_radius'],4.5,(-37,-3.5,56),(0,0,1))).clean()
    for name,d in [('lower_mouth',(0,0,1)),('upper_mouth',(0,0,-1))]:
        p=np.array(P[name]);dd=np.array(d);s=s.cut(cyl(P['bore_radius'],P['depth']+.4,p-.4*dd,d))
    s=s.clean()
    # Open the former rectangular shoulder relief through its upper end.
    # Remove material only; protect the complete upper magnetic collar.
    sections=[]
    for z,xmin,ymax in [(50.7,-35.0,-7.3),(52,-35.6,-6.7),(57,-35.6,-6.7),(59.3,-35.6,-6.7)]:
        sections.append((z,[(xmin,-17),(-25,-17),(-25,ymax),(xmin,ymax)]))
    tool=loft(sections).cut(cyl(4.45,6.5,(-37,-3.5,54.5),(0,0,1)))
    s=s.cut(tool).clean()
    if not s.isValid() or len(s.Solids())!=1 or s.Volume()<=0:raise ValueError('Invalid gold union')
    return s
# CAD06: body arm seat is anchored to the documented BODY magnet FLOOR,
# not to either of the two vertical seats. Coordinates are assembly mm.
BODY_FLOOR=np.array([-34.12030027766649,1.738,44.81169173856035])
BODY_NORMAL=np.array([-.8200813680147678,0,.57224693082185])
BODY_Y=np.array([0.,1.,0.])
BODY_Z=np.array([.57224693082185,0.,.8200813680147678])
BODY_OFFSET=4.85
BODY_MOUTH=BODY_FLOOR+BODY_OFFSET*BODY_NORMAL
P=dict(P,body_floor=BODY_FLOOR.tolist(),body_normal=BODY_NORMAL.tolist(),
       body_mouth=BODY_MOUTH.tolist(),body_mouth_offset_mm=BODY_OFFSET,
       body_collar_radius_mm=4.35,body_backing_nominal_mm=1.8,
       belt_projection_mm=.55)

def build():
    s=build_previous_union()
    # Continuous raised exterior band with short sloped edges.
    def profile(z,extra):
        t=(z-49)/4
        xmin=-47.8+1.3*t;ymin=-9.4+.6*t;ymax=10.1-.2*t;xmax=-33+.5*t
        return outline(xmin-extra,xmax,ymin-extra,ymax+extra)
    belt=loft([(50.8,profile(50.8,0.)),(51.25,profile(51.25,.55)),
               (52.05,profile(52.05,.55)),(52.5,profile(52.5,0.))])
    belt=belt.intersect(cq.Workplane('XY').box(30,40,10,centered=(False,True,False)).translate((-73,0,47)).val())
    s=s.fuse(belt).clean()
    # Widen the lower approach to the existing arm relief; no added material
    # inside the cavity except the deliberate magnet boss below.
    def ellipse(z,x,y,rx,ry):
        return cq.Workplane('XY',origin=(x,y,z)).ellipse(rx,ry).val()
    entry=cq.Solid.makeLoft([ellipse(*a) for a in
        [(40.5,-33,1,9.4,7.6),(43,-33,1,9.45,7.35),(46,-31,1,10,7.3)]],ruled=True)
    s=s.cut(entry).clean()
    boss=cyl(P['body_collar_radius_mm'],P['depth']+P['body_backing_nominal_mm'],BODY_MOUTH,BODY_NORMAL)
    if s.intersect(boss).Volume()<=0:raise ValueError('Unconnected body magnet boss')
    s=s.fuse(boss).cut(cyl(P['bore_radius'],P['depth']+.35,
        BODY_MOUTH-.35*BODY_NORMAL,BODY_NORMAL)).clean()
    if not s.isValid() or len(s.Solids())!=1 or s.Volume()<=0:raise ValueError('Invalid CAD06 union')
    return s

def main(out):
    import trimesh
    gold=build();wrist=build_wrist()
    if not wrist.isValid() or len(wrist.Solids())!=1:raise ValueError('Invalid CAD05')
    overlap=gold.intersect(wrist).Volume();gap=gold.distance(wrist)
    if overlap>1e-6 or gap<.19:raise ValueError('CAD interface collision or clearance')
    checks={}
    for name,d in [('lower_mouth',(0,0,1)),('upper_mouth',(0,0,-1))]:
        p=np.array(P[name]);d=np.array(d);count=0
        for dep in (.05,1.5,2.9,3.0,4.15):
            for r in (0.,1.,2.,2.8,3.5,4.0):
                for t in np.linspace(0,2*np.pi,32,endpoint=False):
                    pt=p+d*dep+np.array([r*np.cos(t),r*np.sin(t),0])
                    if gold.isInside(cq.Vector(*pt),1e-6)!=bool(dep>=3.0 or r>=3.5):raise ValueError('Magnetic seat check failed: '+name)
                    count+=1
        checks[name]=count
    count=0
    for dep in (.05,1.5,2.9,3.0,4.15):
        for r in (0.,1.,2.,2.8,3.5,4.0):
            for t in np.linspace(0,2*np.pi,8,endpoint=False):
                pt=BODY_MOUTH+BODY_NORMAL*dep+r*(np.cos(t)*BODY_Y+np.sin(t)*BODY_Z)
                if gold.isInside(cq.Vector(*pt),1e-6)!=bool(dep>=3.0 or r>=3.5):raise ValueError('Body seat check failed')
                count+=1
    checks['body']=count
    out.mkdir(parents=True,exist_ok=False);assets={}
    for name,s in [('Muneca_L_CAD05',wrist),('Union_L_CAD06',gold)]:
        cq.exporters.export(s,str(out/(name+'.step')))
        cq.exporters.export(s,str(out/(name+'.stl')),tolerance=.035 if 'Union' in name else .045,angularTolerance=.1 if 'Union' in name else .12)
        m=trimesh.load(str(out/(name+'.stl')),force='mesh')
        if not m.is_watertight or not m.is_winding_consistent or m.volume<=0:raise ValueError('Invalid tessellation '+name)
        p=out/(name+'.npz');np.savez_compressed(p,vertices=np.asarray(m.vertices),faces=np.asarray(m.faces))
        assets[name]={'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'vertices':len(m.vertices),'triangles':len(m.faces),'cad_faces':len(s.Faces()),'volume_mm3':s.Volume()}
    report={'revision':'CAD06','wrist_revision':'CAD05','status':'Visual and dimensional candidate only; not approved for printing','parameters':P,'assets':assets,'exact_pair_intersection_mm3':overlap,'exact_pair_distance_mm':gap,'seat_point_checks':checks}
    (out/'manifest.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print(json.dumps(report,indent=2))
if __name__=='__main__':
    project=Path(__file__).resolve().parent.parent
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,default=project/'generated'/'CAD06');main(p.parse_args().output)
