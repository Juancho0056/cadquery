"""Editable internal magnet carriers and gap test fixture. Dimensions in mm."""
from dataclasses import dataclass
import math
import cadquery as cq
import numpy as np
from .magnets import MagnetSpec

@dataclass(frozen=True)
class CarrierSpec:
    magnet: MagnetSpec = MagnetSpec()
    floor: float = 1.6
    def __post_init__(self):
        if not math.isfinite(self.floor) or self.floor < self.magnet.wall:
            raise ValueError('Floor below target wall')
    @property
    def radius(self): return self.magnet.width/2+self.magnet.wall
    @property
    def height(self): return self.magnet.gap+self.floor

def carrier(spec=CarrierSpec()):
    """Opening at Z=0, material extends in +Z. Insert disk from -Z."""
    o=cq.Solid.makeCylinder(spec.radius,spec.height)
    tool=cq.Solid.makeCylinder(spec.magnet.width/2,spec.magnet.gap)
    s=o.cut(tool).clean()
    assert s.isValid() and len(s.Solids())==1
    return s

def positioned_carrier(opening, axis, spec=CarrierSpec()):
    a=np.asarray(axis,float); p=np.asarray(opening,float)
    if a.shape!=(3,) or p.shape!=(3,) or not np.isfinite(np.r_[a,p]).all() or not np.isclose(np.linalg.norm(a),1):
        raise ValueError('Invalid opening or unit axis')
    ref=np.eye(3)[np.argmin(abs(a))]; x=ref-a*(ref@a); x/=np.linalg.norm(x)
    return carrier(spec).moved(cq.Plane(origin=tuple(p),xDir=tuple(x),normal=tuple(a)).location)

def fixture_holder(spec=CarrierSpec()):
    """Flat base, upward pocket, two symmetric cord holes in flange."""
    base=cq.Workplane('XY').box(24,14,spec.floor,centered=(True,True,False)).edges('|Z').fillet(1.5).val()
    boss=cq.Solid.makeCylinder(spec.radius,spec.magnet.gap,cq.Vector(0,0,spec.floor))
    s=base.fuse(boss).cut(cq.Solid.makeCylinder(spec.magnet.width/2,spec.magnet.gap,cq.Vector(0,0,spec.floor)))
    for x in (-8.5,8.5):s=s.cut(cq.Solid.makeCylinder(1.6,spec.floor,cq.Vector(x,0,0)))
    return s.clean()

def spacer(thickness):
    """Flat 16x16 mm contact pad, no raised contact label."""
    if not math.isfinite(thickness) or not .4<=thickness<=10:raise ValueError('Invalid spacer thickness')
    return cq.Workplane('XY').box(16,16,thickness,centered=(True,True,False)).edges('|Z').fillet(1).val()

def screen_carrier(rows, opening, shift, spec=CarrierSpec(), clearance=.4):
    """Sampled axial screening. Each row: (radius, body_outer, shell_intervals).
    No continuous collision or bonding/strength certification. Unknown rows fail.
    """
    if not np.isfinite([opening,shift,clearance]).all() or clearance<0 or not rows:raise ValueError('Invalid samples')
    if not np.isfinite([spec.radius,spec.height]).all():raise ValueError('Invalid carrier')
    breach=body=contact=missing=0; min_reserve=float('inf'); total=0
    for r,b,intervals in rows:
        if r>spec.radius:continue
        total+=1
        if not np.isfinite([r,b]).all() or r<0 or not intervals:
            missing+=1;continue
        intervals=np.asarray(intervals,float)
        if intervals.ndim!=2 or intervals.shape[1]!=2 or not np.isfinite(intervals).all() or np.any(intervals[:,1]<intervals[:,0]):
            missing+=1;continue
        intervals=intervals+shift
        start=opening+(spec.magnet.gap if r<spec.magnet.width/2 else 0.)
        end=opening+spec.height
        reserve=float(intervals[:,1].max()-end); min_reserve=min(min_reserve,reserve)
        breach+=reserve< -1e-6
        body+=start<b+clearance-1e-6
        contact+=bool(np.any(np.minimum(intervals[:,1],end)-np.maximum(intervals[:,0],start)>.2))
    return dict(samples=total,missing=missing,outer_breach=int(breach),body_clearance_fail=int(body),shell_overlap_samples=int(contact),min_axial_reserve_mm=None if not math.isfinite(min_reserve) else min_reserve,screen_pass=bool(total and not missing and not breach and not body and contact>0))
