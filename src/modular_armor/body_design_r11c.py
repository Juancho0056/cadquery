"""Original editable stylized body, R11C. Millimeters. Visual prototype only."""
from dataclasses import dataclass
import cadquery as cq
import numpy as np

@dataclass(frozen=True)
class BodyDesign:
    # z, half-width X, half-depth Y, center Y; negative Y is front.
    stations: tuple = ((12,21,20,2),(16,27,25,2),(24,30.5,28.5,1.5),(34,32.4,30.0,1),(46,32.2,30.2,1),(56,28.5,27.2,1.5),(64,23.0,23.2,2),(70,20.5,23.7,-1),(76,22.0,29.0,-6),(83,23.5,32.0,-8),(90,23.4,32.1,-8),(96,22.1,29.2,-6),(102,18.0,22.0,-2),(106,11.5,13.0,1),(108,3.2,3.8,2))
    arm_root: tuple=(22,1,62)
    arm_tip: tuple=(32,-1,43)
    arm_width: float=5.3
    arm_depth: float=6.0
    ear_center: tuple=(15,12,104.5)
    ear_radii: tuple=(3.8,3.0,4.6)
    muzzle_center_z: float=83.7
    muzzle_width: float=14.9
    muzzle_height: float=12.1
    muzzle_cut_y: float=-24.0
    eye_center: tuple=(17.9,-19.5,94.5)
    eye_width: float=3.1
    eye_height: float=1.0
    cavity_stations: tuple=((25,26,24,1),(36,29,26.8,1),(46,28.4,26.5,1),(56,24.5,23.3,1.5),(64,17.5,17.5,1),(68,8,8,1),(70,1.5,1.5,1))

def oval_loft(stations):
    if len(stations)<2 or any(a[0]>=b[0] for a,b in zip(stations,stations[1:])):raise ValueError('invalid stations')
    wires=[cq.Workplane('XY',origin=(0,y,z)).ellipse(rx,ry).val() for z,rx,ry,y in stations]
    s=cq.Solid.makeLoft(wires,ruled=False).clean()
    if not s.isValid() or len(s.Solids())!=1 or s.Volume()<=0:raise ValueError('invalid loft')
    return s

def ellipsoid(center,radii):
    m=cq.Matrix([[radii[0],0,0,center[0]],[0,radii[1],0,center[1]],[0,0,radii[2],center[2]],[0,0,0,1]])
    return cq.Solid.makeSphere(1,angleDegrees1=-90,angleDegrees2=90).transformGeometry(m)

def arm(spec,side):
    a=cq.Vector(side*spec.arm_root[0],spec.arm_root[1],spec.arm_root[2]); b=cq.Vector(side*spec.arm_tip[0],spec.arm_tip[1],spec.arm_tip[2]);axis=(b-a).normalized()
    wires=[]
    for f,k in [(0,.66),(.23,1),(.52,.98),(.81,.86),(1,.70)]:
        p=cq.Plane(origin=a+(b-a)*f,xDir=(0,1,0),normal=axis)
        wires.append(cq.Workplane(p).ellipse(spec.arm_depth*k,spec.arm_width*k).val())
    return cq.Solid.makeLoft(wires,ruled=False).clean(),b,axis

def front_ellipse(x,z,rx,rz,back,front=-55):
    p=cq.Plane(origin=(x,back,z),xDir=(1,0,0),normal=(0,-1,0))
    return cq.Workplane(p).ellipse(rx,rz).extrude(back-front).val()

def front_poly(points,back=-30,front=-55):
    wire=cq.Wire.makePolygon([cq.Vector(x,back,z) for x,z in points],close=True)
    return cq.Solid.extrudeLinear(wire,[],cq.Vector(0,front-back,0))

def build(spec=BodyDesign()):
    whole=oval_loft(spec.stations)
    split_z=27.0
    core=whole.intersect(cq.Solid.makeBox(200,200,150,cq.Vector(-100,-100,split_z))).clean()
    lower=whole.intersect(cq.Solid.makeBox(200,200,split_z,cq.Vector(-100,-100,0))).clean()
    arms=[arm(spec,s) for s in (-1,1)]
    outer=core.fuse(*[a[0] for a in arms]).clean()
    upper=outer.cut(oval_loft(spec.cavity_stations)).clean()
    # The muzzle is extracted from the continuous skin, not a ball glued on the face.
    muzzle_tool=front_ellipse(0,spec.muzzle_center_z,spec.muzzle_width,spec.muzzle_height,spec.muzzle_cut_y)
    muzzle=upper.intersect(muzzle_tool).clean();upper=upper.cut(muzzle_tool).clean()
    # Recessed facial inlays share the original muzzle surface, with no protrusion.
    nose_tool=front_poly([(-4.7,89.9),(-3.8,91.0),(0,90.4),(3.8,91.0),(4.7,89.9),(0.8,87.9),(.65,81.5),(4.2,79.0),(3.4,78.2),(0,80.3),(-3.4,78.2),(-4.2,79.0),(-.65,81.5),(-.8,87.9)],back=-23)
    face=muzzle.intersect(nose_tool).clean();muzzle=muzzle.cut(nose_tool).clean()
    parts={'Body_upper':(upper,0),'Body_lower':(lower,0),'Muzzle':(muzzle,1),'Nose_mouth':(face,2)}
    for side,(a,b,axis) in zip((-1,1),arms):
        tag='L' if side<0 else 'R'
        hand=ellipsoid(tuple(b+axis*1.0),(4.3,4.5,4.1)).cut(outer).clean()
        e=spec.ear_center; ear=ellipsoid((side*e[0],e[1],e[2]),spec.ear_radii).rotate((side*e[0],e[1],e[2]),(side*e[0],e[1]+1,e[2]),side*15).cut(outer).clean()
        foot=ellipsoid((side*13.0,-7,10),(9.5,14.5,5.4)).cut(lower).clean()
        # Eye tool projected along an oblique axis onto the actual head, cut/inlaid.
        x,y,z=spec.eye_center
        normal=cq.Vector(side*.72,-.694,0).normalized()
        plane=cq.Plane(origin=(side*x,y,z),xDir=(.694,side*.72,0),normal=normal)
        tool=cq.Workplane(plane).ellipse(spec.eye_width,spec.eye_height).extrude(14,both=True).val()
        eye=upper.intersect(tool).clean();upper=upper.cut(tool).clean()
        parts.update({f'Hand_{tag}':(hand,0),f'Ear_{tag}':(ear,0),f'Foot_{tag}':(foot,0),f'Eye_{tag}':(eye,2)})
    parts['Body_upper']=(upper,0)
    for name,(s,c) in parts.items():
        if not s.isValid() or len(s.Solids())!=1 or s.Volume()<=0:raise ValueError(f'invalid {name}: {len(s.Solids())}, {s.Volume()}')
    return parts
