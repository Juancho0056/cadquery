"""CAD17 visual paint/material zones. Geometry is still one solid."""
import numpy as np
from build_chest_CAD17 import ROWS,BAND,LOW,ARROWS,mirror
def inside(points,poly):
    x,z=points.T;result=np.zeros(len(points),bool)
    for (a,b),(c,d) in zip(poly,poly[1:]+poly[:1]):
        if abs(d-b)>1e-12:result^=((b>z)!=(d>z))&(x<(c-a)*(z-b)/(d-b)+a)
    return result
def face_colors(v,f):
    q=np.asarray(v)[np.asarray(f)].mean(1);x,y,z=q.T;coords=q[:,[0,2]]
    zs=np.asarray([r[0] for r in ROWS])
    ys=np.array([np.interp(b,zs,[np.interp(abs(a),np.arange(0,33,4),r[2]) for r in ROWS]) for a,b in zip(x,z)])
    out=np.zeros(len(f),np.uint8)
    for p in [BAND,LOW,*ARROWS]+[mirror(p) for p in [BAND,LOW,*ARROWS]]:out[inside(coords,p)&(y<ys-.08)]=1
    offset=-36.8+.34*(z-46)-y
    def hexpoly(r):return [(r*np.cos(t),46+r*np.sin(t)) for t in np.arange(6)*np.pi/3]
    mask=inside(coords,hexpoly(8.75))&(offset>0.01);out[mask]=1
    out[mask&inside(coords,hexpoly(7.12))&(offset>=1.01)]=0
    out[mask&inside(coords,hexpoly(5.22))&(offset>=1.91)]=2
    return out
