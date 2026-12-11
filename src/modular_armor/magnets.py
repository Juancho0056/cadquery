"""Parametric magnetic interfaces, mm. Slot X is thickness, Y diameter, Z insertion."""
from dataclasses import dataclass
import cadquery as cq

@dataclass(frozen=True)
class MagnetSpec:
    diameter: float=6.0
    thickness: float=2.7
    diameter_clearance: float=.2
    thickness_clearance: float=.1
    wall: float=1.6
    @property
    def width(self): return self.diameter+self.diameter_clearance
    @property
    def gap(self): return self.thickness+self.thickness_clearance
    def __post_init__(self):
        if min(self.diameter,self.thickness,self.wall)<=0 or min(self.diameter_clearance,self.thickness_clearance)<0:raise ValueError('Invalid dimensions')

def slot_tool(spec=MagnetSpec(),entry=7.0):
    """Disk-shaped terminal with straight entry; opens toward -Z."""
    if entry<spec.width/2:raise ValueError('Entry length too short')
    disk=cq.Solid.makeCylinder(spec.width/2,spec.gap,cq.Vector(-spec.gap/2,0,0),cq.Vector(1,0,0))
    channel=cq.Solid.makeBox(spec.gap,spec.width,entry,cq.Vector(-spec.gap/2,-spec.width/2,-entry))
    return disk.fuse(channel).clean()

def pocket_tool(spec=MagnetSpec()):
    return cq.Solid.makeCylinder(spec.width/2,spec.gap)

def slot_carrier(spec=MagnetSpec(),entry=7.0):
    w=spec.wall;g=spec.gap;d=spec.width
    outer=cq.Solid.makeBox(g+2*w,d+2*w,entry+d/2+w,cq.Vector(-g/2-w,-d/2-w,-entry))
    return outer.cut(slot_tool(spec,entry)).clean()

def circular_carrier(spec=MagnetSpec()):
    outer=cq.Solid.makeCylinder(spec.width/2+spec.wall,spec.gap+spec.wall)
    return outer.cut(pocket_tool(spec).translate(cq.Vector(0,0,spec.wall))).clean()
