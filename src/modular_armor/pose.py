"""Rigid alignment proposal for two paired magnetic seats. Units: mm; row vectors."""
import numpy as np
from scipy.spatial.transform import Rotation

def candidate(bc,bn,ac,an,gap=1.5,thickness=2.7):
    bc,bn,ac,an=map(lambda x:np.asarray(x,float),(bc,bn,ac,an))
    if any(x.shape!=(2,3) for x in (bc,bn,ac,an)):raise ValueError('Two paired seats required')
    if not all(np.allclose(np.linalg.norm(x,axis=1),1,atol=1e-5) for x in (bn,an)):raise ValueError('Unit normals required')
    def frame(c,n):
        x=c[1]-c[0];x/=np.linalg.norm(x);y=n.mean(0);y-=x*(x@y);y/=np.linalg.norm(y);return np.array([x,y,np.cross(x,y)])
    r=frame(ac,an).T@frame(bc,-bn)
    target=bc+bn*(thickness+gap);t=target.mean(0)-ac.mean(0)@r
    angle=lambda n:float(np.degrees(np.arccos(np.clip(n[0]@n[1],-1,1))))
    return r,t,dict(rotation_deg=float(np.degrees(Rotation.from_matrix(r.T).magnitude())),midpoint_displacement_mm=float(np.linalg.norm(target.mean(0)-ac.mean(0))),body_spacing_mm=float(np.linalg.norm(bc[1]-bc[0])),armor_spacing_mm=float(np.linalg.norm(ac[1]-ac[0])),min_max_axis_error_deg=abs(angle(bn)-angle(an))/2)
