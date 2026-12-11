"""Rigid local frames and magnetic pairing checks for native CAD geometry (mm)."""
from dataclasses import dataclass
import numpy as np
import cadquery as cq
from .magnets import MagnetSpec, slot_tool, pocket_tool

@dataclass(frozen=True)
class InterfaceFrame:
    origin: tuple
    normal: tuple
    insertion: tuple
    def __post_init__(self):
        o,n,z=map(lambda v:np.asarray(v,dtype=float),(self.origin,self.normal,self.insertion))
        if any(v.shape!=(3,) or not np.isfinite(v).all() for v in (o,n,z)):raise ValueError('Invalid frame')
        if abs(np.linalg.norm(n)-1)>1e-6 or abs(np.linalg.norm(z)-1)>1e-6 or abs(n@z)>1e-6:raise ValueError('Frame must be orthonormal')
    def location(self):
        return cq.Plane(origin=self.origin,xDir=self.normal,normal=self.insertion).location
    def slot(self,spec=MagnetSpec(),entry=7.0):
        return slot_tool(spec,entry).moved(self.location())
    def disk(self,spec=MagnetSpec()):
        s=cq.Solid.makeCylinder(spec.diameter/2,spec.thickness,cq.Vector(-spec.thickness/2,0,0),cq.Vector(1,0,0))
        return s.moved(self.location())
    def pocket(self,spec=MagnetSpec()):
        # Canonical cylindrical pocket opens on local +X, toward the mating component.
        return cq.Solid.makeCylinder(spec.width/2,spec.gap,cq.Vector(-spec.gap/2,0,0),cq.Vector(1,0,0)).moved(self.location())

def pairing(a,b,spec=MagnetSpec(),max_offset=.2,max_angle_deg=5,max_gap=4.):
    """Geometric screening only; outward normals must face each other. No force prediction."""
    n=np.array(a.normal);m=np.array(b.normal);d=np.array(b.origin)-np.array(a.origin)
    axial=float(d@n);offset=float(np.linalg.norm(d-axial*n));angle=float(np.degrees(np.arccos(np.clip(-n@m,-1,1))))
    gap=axial-spec.thickness
    return dict(center_distance_mm=float(np.linalg.norm(d)),lateral_offset_mm=offset,axis_error_deg=angle,nominal_face_gap_mm=gap,geometry_pass=bool(offset<=max_offset and angle<=max_angle_deg and 0<=gap<=max_gap),magnetic_force='NOT_RUN',polarity='NOT_RUN')
