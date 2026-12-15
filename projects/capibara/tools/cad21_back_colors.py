"""Material labels for the planar CAD21 back, one printable solid."""
import numpy as np
from build_back_CAD21 import RIGHT,CENTER,mirror,fitted_plane
from cad19_chest_colors import inside

def face_colors(v,f):
    q=np.asarray(v)[np.asarray(f)].mean(1);x,y,z=q.T;out=np.zeros(len(f),np.uint8)
    planes={n:fitted_plane(p,h) for n,p,h in CENTER+RIGHT+[(n+'_L',mirror(p),h) for n,p,h in RIGHT]}
    p=[(13,51.4),(25.4,57.2),(25.7,55.4),(15.6,50),(14,47),(12.7,48.8)]
    neck=[(-9,72),(-5.5,69),(5.5,69),(9,72),(8,73.1),(5,70.7),(-5,70.7),(-8,73.1)]
    gold=[(p,planes['wing'],.05),(mirror(p),planes['wing_L'],.05),([(-5,35.7),(5,35.7),(4.5,34.1),(-4.5,34.1)],planes['lumbar'],.05),(neck,fitted_plane(neck,4.2),-.53)]
    for p,c,t in gold:out[inside(q[:,[0,2]],p)&(y-(c[0]*x+c[1]*z+c[2])>t)]=1
    return out
