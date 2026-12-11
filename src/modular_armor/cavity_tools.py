"""Native CAD cavity and magnetic tools from sampled assembly surfaces, mm.
No Boolean cuts on reference meshes; directional tests are not thickness certification.
"""
import numpy as np
import cadquery as cq
from scipy.interpolate import RegularGridInterpolator
from .magnets import MagnetSpec


def clearance_tool(xs, zs, outward_surface, sign, clearance=.4, inner=-2.):
    """Ruled solid from measured XZ stations in a common assembly frame.
    The positive scalar surface is measured along sign*Y. Verify sampling errors
    and exterior reserve independently before subtracting this tool.
    """
    xs, zs, ys = map(lambda a: np.asarray(a, float), (xs, zs, outward_surface))
    if sign not in (-1, 1) or clearance < 0 or not np.isfinite([clearance, inner]).all():
        raise ValueError('Invalid clearance or direction')
    if xs.ndim != 1 or zs.ndim != 1 or len(xs) < 2 or len(zs) < 2 or ys.shape != (len(zs), len(xs)):
        raise ValueError('Invalid stations')
    if not all(np.isfinite(a).all() for a in (xs, zs, ys)) or np.any(np.diff(xs) <= 0) or np.any(np.diff(zs) <= 0) or np.any(ys+clearance <= inner):
        raise ValueError('Invalid station coordinates or inverted envelope')
    wires = []
    for z, row in zip(zs, ys):
        p = [(xs[0], sign*inner, z), *[(x, sign*(y+clearance), z) for x, y in zip(xs,row)], (xs[-1], sign*inner, z)]
        wires.append(cq.Wire.makePolygon([cq.Vector(*map(float,v)) for v in p], close=True))
    s = cq.Solid.makeLoft(wires, ruled=True).clean()
    if not s.isValid() or len(s.Solids()) != 1 or s.Volume() <= 0:
        raise ValueError('Invalid clearance tool')
    return s


def envelope_screen(xs,zs,ys,samples,clearance=.4):
    """Screen interpolated height field; not a direct B-Rep distance measurement."""
    samples=np.asarray(samples,float)
    if samples.ndim!=2 or samples.shape[1]!=3 or not len(samples) or not np.isfinite(samples).all():
        raise ValueError('Expected [x,z,outward_y] samples')
    ip=RegularGridInterpolator((zs,xs),ys,bounds_error=True)
    error=ip(samples[:,[1,0]])-samples[:,2]
    return dict(samples=len(error),min_nominal_clearance_mm=float(error.min()+clearance),max_nominal_clearance_mm=float(error.max()+clearance),below_target=int((error<-.001).sum()),interpolation_pass=bool(np.all(error>=-.001)))


def aligned_tools(x,z,opening,sign,spec=MagnetSpec()):
    """Disk and cylindrical pocket coaxial along sign*Y, from body-facing opening."""
    if sign not in (-1,1) or not np.isfinite([x,z,opening]).all():
        raise ValueError('Invalid seat frame')
    axis=cq.Vector(0,sign,0);p=cq.Vector(x,sign*opening,z)
    return (cq.Solid.makeCylinder(spec.width/2,spec.gap,p,axis),cq.Solid.makeCylinder(spec.diameter/2,spec.thickness,p,axis))


def seat_screen(samples,opening,shift,body_center_outward,spec=MagnetSpec(),max_gap=4.):
    """Rows: body outward, innermost shell, outermost interval start/end.
    Screen *outermost interval* support only. Other intervals may exist; no
    continuous wall, connected carrier, insertion or magnetic force claim.
    """
    r=np.asarray(samples,float)
    if r.ndim!=2 or r.shape[1]!=4 or not len(r) or not np.isfinite(r).all() or not np.isfinite([opening,shift,body_center_outward,max_gap]).all() or np.any(r[:,1]>r[:,2]) or np.any(r[:,2]>r[:,3]):
        raise ValueError('Invalid seat samples')
    floor=opening+spec.gap;reserve=r[:,3]+shift-floor
    unsupported=r[:,2]+shift>floor+1e-7
    gap=opening-body_center_outward-spec.thickness/2
    clearance=opening-r[:,0]
    return dict(samples=len(r),min_axial_reserve_mm=float(reserve.min()),outer_breach_samples=int((reserve<0).sum()),below_wall_samples=int((reserve<spec.wall).sum()),unsupported_outermost_interval_samples=int(unsupported.sum()),nominal_face_gap_mm=float(gap),min_opening_clearance_mm=float(clearance.min()),screen_pass=bool(np.all(reserve>=spec.wall) and not unsupported.any() and np.all(clearance>=0) and 0<=gap<=max_gap))
