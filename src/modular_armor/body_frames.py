"""R07 arm frames in the body mesh's local coordinates, NOT print/assembly coordinates."""
import argparse,json
from pathlib import Path
import numpy as np
import cadquery as cq
from .interfaces import InterfaceFrame

def arm_frames(center_x=41.141,inward_shift=2.8):
    n=np.array([.821,0,-.571]);n/=np.linalg.norm(n);t=np.array([-n[2],0,n[0]])
    o=n*(-7.863+inward_shift)+np.array([0.,35.141,0.])+t*21.62
    result={}
    for sign,label in ((1,'arm_left'),(-1,'arm_right')):
        p=o.copy();p[0]=center_x+sign*(p[0]-center_x)
        # Inward direction used by repair, reverse for outward magnetic normal.
        normal=-n*np.array([sign,1,1]);insertion=t*np.array([sign,1,1])
        result[label]=InterfaceFrame(tuple(p),tuple(normal),tuple(insertion))
    return result

def export(output):
    out=Path(output);out.mkdir(parents=True,exist_ok=True);frames=arm_frames();solids=[]
    for name,f in frames.items():
        for suffix,s in [('slot_tool',f.slot()),('magnet',f.disk())]:
            path=out/f'{name}_{suffix}.step';assert s.isValid() and len(s.Solids())==1
            cq.exporters.export(s,str(path));r=cq.importers.importStep(str(path)).val();assert r.isValid() and len(r.Solids())==1
            if suffix=='magnet':solids.append(s)
    cq.exporters.export(cq.Compound.makeCompound(solids),str(out/'arm_magnets.step'))
    (out/'frames.json').write_text(json.dumps({k:vars(v) for k,v in frames.items()},indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('output');a=p.parse_args();export(a.output)
