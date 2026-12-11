"""Original stylized body concept, native CadQuery, millimeters. Visual prototype only."""
from dataclasses import dataclass
import cadquery as cq

@dataclass(frozen=True)
class BodyDesign:
    # Station: height, half width, half depth, center Y. Front is -Y.
    stations: tuple=((31,31.4,31.6,0),(37,33,32.4,0),(47,33.5,32,0),(57,31.4,29.5,0),(66,27,26.5,0),(72,24.8,25.7,-.8),(82,24.5,27.0,-2.2),(93,23.5,26.8,-2.8),(101,21.2,23.4,-3),(108,15.9,17,-3.2),(112,8.0,8.7,-3.2),(113.2,2.0,2.2,-3.2))
    arm_root: tuple=(24,0,65)
    arm_tip: tuple=(36,0,48)
    arm_width: float=6.4
    arm_depth: float=7.1
    muzzle_width: float=15.5
    muzzle_height: float=16.0
    muzzle_z: float=86.0
    wall: float=3.2

def oval_loft(stations, axis='z'):
    wires=[]
    for z,rx,ry,y in stations:
        if min(rx,ry)<=0: raise ValueError('positive radii required')
        if axis=='z': plane=cq.Plane(origin=(0,y,z),xDir=(1,0,0),normal=(0,0,1))
        else: plane=cq.Plane(origin=(0,z,y),xDir=(1,0,0),normal=(0,-1,0))
        wires.append(cq.Workplane(plane).ellipse(rx,ry).val())
    s=cq.Solid.makeLoft(wires,ruled=False).clean()
    if not s.isValid() or len(s.Solids())!=1 or s.Volume()<=0: raise ValueError('invalid loft')
    return s

def ellipsoid(center,radii):
    m=cq.Matrix([[radii[0],0,0,center[0]],[0,radii[1],0,center[1]],[0,0,radii[2],center[2]],[0,0,0,1]])
    return cq.Solid.makeSphere(1,angleDegrees1=-90,angleDegrees2=90).transformGeometry(m)

def arm(spec,side):
    a=cq.Vector(side*spec.arm_root[0],spec.arm_root[1],spec.arm_root[2]); b=cq.Vector(side*spec.arm_tip[0],spec.arm_tip[1],spec.arm_tip[2]);axis=(b-a).normalized()
    wires=[]
    for f,k in [(0,.65),(.20,1),(.50,1),(.79,.89),(1,.69)]:
        c=a+(b-a)*f; p=cq.Plane(origin=c,xDir=(0,1,0),normal=axis)
        wires.append(cq.Workplane(p).ellipse(spec.arm_depth*k,spec.arm_width*k).val())
    s=cq.Solid.makeLoft(wires,ruled=False).clean()
    return s, b, axis

def build(spec=BodyDesign()):
    core=oval_loft(spec.stations); arms=[arm(spec,s) for s in (-1,1)]
    upper=core.fuse(*[a[0] for a in arms]).clean()
    # Native independent cavity, open through base. No magnet cuts in this visual iteration.
    inner=oval_loft(((29,27.9,28.1,0),(35,29.5,28.8,0),(45,30,28.5,0),(55,27.6,25.8,0),(62,22,22,0),(68,14,15,0),(71,2,2,0)))
    upper=upper.cut(inner).clean()
    if not upper.isValid() or len(upper.Solids())!=1:raise ValueError('upper invalid')
    lower=oval_loft(((15,23,23,1),(17,27,26,1),(23,30.6,30.5,.5),(28,31.5,31.5,0),(31,31.4,31.6,0)))
    muzzle=oval_loft(((-24,11.9,13.0,spec.muzzle_z),(-29, spec.muzzle_width,spec.muzzle_height,spec.muzzle_z),(-34,14.6,15.0,spec.muzzle_z),(-38,10.5,11.2,spec.muzzle_z),(-39.5,4.0,5.0,spec.muzzle_z)),axis='y')
    upper=upper.cut(muzzle).clean()
    parts={'Body_upper':(upper,0),'Body_lower':(lower,0),'Muzzle':(muzzle,1)}
    for side,(a,b,axis) in zip((-1,1),arms):
        tag='L' if side<0 else 'R'
        hand=ellipsoid(tuple(b+axis*2),(5.6,5.7,5.3)).cut(upper).clean()
        ear=ellipsoid((side*16,7,109),(5.1,4.8,8.0)).rotate((side*16,7,109),(side*16,8,109),side*20).cut(upper).clean()
        foot=ellipsoid((side*14,-7,12.0),(10,16,7)).cut(lower).clean()
        eye=ellipsoid((side*17,-21.4,96),(3.0,2.0,1.65)).cut(upper).cut(muzzle).clean()
        parts.update({f'Hand_{tag}':(hand,1),f'Ear_{tag}':(ear,0),f'Foot_{tag}':(foot,1),f'Eye_{tag}':(eye,2)})
    nose=ellipsoid((0,-39.2,91.5),(5.6,1.9,2.5)).cut(muzzle).clean()
    parts['Nose']=(nose,2)
    for label,s in [('Mouth_stem',cq.Solid.makeCylinder(.75,7,cq.Vector(0,-39.1,91),cq.Vector(0,0,-1))),('Mouth_L',ellipsoid((-2.0,-38.9,83.5),(3.2,.8,.8)).rotate((-2,-38.9,83.5),(-2,-37.9,83.5),-26)),('Mouth_R',ellipsoid((2,-38.9,83.5),(3.2,.8,.8)).rotate((2,-38.9,83.5),(2,-37.9,83.5),26))]:
        parts[label]=(s.cut(muzzle).clean(),2)
    for name,(s,c) in parts.items():
        if not s.isValid() or len(s.Solids())!=1 or s.Volume()<=0:raise ValueError(f'invalid {name}: {len(s.Solids())}')
    return parts
