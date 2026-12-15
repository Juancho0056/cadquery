"""Gold accent material zones for CAD20, single printable solid."""
import numpy as np
from build_back_CAD20 import ROWS,GOLD,mirror
from cad19_chest_colors import inside
def face_colors(v,f):
    q=np.asarray(v)[np.asarray(f)].mean(1);x,y,z=q.T
    zs=np.asarray([r[0] for r in ROWS])
    ys=np.array([np.interp(b,zs,[np.interp(abs(a),np.arange(0,37,4),r[2]) for r in ROWS]) for a,b in zip(x,z)])
    out=np.zeros(len(f),np.uint8)
    for p in [GOLD[0],mirror(GOLD[0]),GOLD[1],GOLD[2]]:
        out[inside(q[:,[0,2]],p)&(y>ys+.8)]=1
    return out
