"""Editable section-loft body prototype (mm), independent of source tessellation.
Profiles are local JSON parameters. This is a new CAD surface, not the original CAD history.
"""
from dataclasses import dataclass
import numpy as np
import cadquery as cq

@dataclass(frozen=True)
class BodyProfile:
    z: float
    points: tuple
    def __post_init__(self):
        a=np.asarray(self.points,float)
        if not np.isfinite(self.z) or a.ndim!=2 or a.shape[1]!=2 or len(a)<8 or not np.isfinite(a).all():raise ValueError('Invalid profile')
        if np.linalg.norm(a[0]-a[-1])<1e-8:raise ValueError('Use nonduplicated periodic points')

def loft(profiles,ruled=True):
    if len(profiles)<2 or any(b.z<=a.z for a,b in zip(profiles,profiles[1:])):raise ValueError('Stations must increase')
    if len(set(len(p.points) for p in profiles))!=1:raise ValueError('Consistent point count required')
    wires=[]
    for p in profiles:
        edge=cq.Edge.makeSpline([cq.Vector(x,y,p.z) for x,y in p.points],periodic=True)
        wires.append(cq.Wire.assembleEdges([edge]))
    s=cq.Solid.makeLoft(wires,ruled=ruled).clean()
    if not s.isValid() or len(s.Solids())!=1 or s.Volume()<=0:raise ValueError('Invalid loft')
    return s

def inset_profiles(profiles,wall=3.2,roof_start=57.,roof_end=68.,bottom_extension=1.):
    """Radial inset, not a constant-normal offset. Interior access open at base.
    The roof tapers toward a small cap; measure actual thickness separately.
    """
    if wall<=0 or roof_end<=roof_start or bottom_extension<=0:raise ValueError('Invalid cavity')
    out=[]
    for p in profiles:
        if p.z>=roof_end:break
        a=np.asarray(p.points,float);c=a.mean(axis=0);v=a-c;r=np.linalg.norm(v,axis=1)
        if np.min(r)<=wall:raise ValueError('Inset exceeds profile radius')
        f=1 if p.z<=roof_start else np.sqrt(max(.01,1-((p.z-roof_start)/(roof_end-roof_start))**2))
        q=c+v*((r-wall)/r*f)[:,None];out.append(BodyProfile(p.z,tuple(map(tuple,q))))
    if len(out)<3:raise ValueError('Insufficient cavity profiles')
    out.insert(0,BodyProfile(out[0].z-bottom_extension,out[0].points))
    last=out[-1];c=np.asarray(last.points).mean(axis=0);q=c+(np.asarray(last.points)-c)*.03
    out.append(BodyProfile(roof_end,tuple(map(tuple,q))))
    return out

def hollow_body(profiles,interior):
    outer=loft(profiles);inner=loft(interior)
    result=outer.cut(inner).clean()
    if not result.isValid() or len(result.Solids())!=1 or not 0<result.Volume()<outer.Volume():raise ValueError('Invalid open body')
    return outer,inner,result

def rear_seat(shell,outer,x,z,floor,diameter=6.2,depth=2.8,wall=1.6,bridge=1.5):
    """Inward-facing seat, Y outward. Boss extends into accessible cavity.
    Clip to exterior, then cut exact bore. Must validate continuous skin and access.
    """
    if min(diameter,depth,wall,bridge)<=0:raise ValueError('Invalid seat')
    axis=cq.Vector(0,1,0);opening=floor-depth
    boss=cq.Solid.makeCylinder(diameter/2+wall,depth+wall+bridge,cq.Vector(x,opening,z),axis).intersect(outer)
    if boss.Volume()<=0 or shell.intersect(boss).Volume()<=1e-5:raise ValueError('Unconnected boss')
    tool=cq.Solid.makeCylinder(diameter/2,depth+bridge,cq.Vector(x,opening-bridge,z),axis)
    out=shell.fuse(boss).cut(tool).clean()
    if not out.isValid() or len(out.Solids())!=1 or out.Volume()<=0:raise ValueError('Invalid seat')
    disk=cq.Solid.makeCylinder(3,2.7,cq.Vector(x,floor-2.7,z),axis)
    if out.intersect(disk).Volume()>1e-5:raise ValueError('Magnet intersects body')
    return out,disk,tool
