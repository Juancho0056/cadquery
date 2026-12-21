"""CAD59: measure anatomical continuity of cumulative CAD58, without altering solids."""
import json
from pathlib import Path
import numpy as np
import cadquery as cq
from scipy.ndimage import distance_transform_edt
from build_arm_CAD47 import mesh
from build_torso_CAD25 import grid
from cad07_body_reference import body
def main():
    project=Path(__file__).resolve().parent.parent;g=project/'generated';out=g/'CAD59'
    lo=(-65,-20,18);shape=(201,161,241);h=.25
    refs=body(project/'master')
    b=np.zeros(shape,bool)
    for k in ('Body_upper','Hand_L'):
        v,f=refs[k];b|=grid(v,f,lo,shape)
    parts={}
    for k in ('shoulder','gold','wrist','glove'):
        s=cq.importers.importStep(str(g/'CAD58'/f'INSPECT_{k}_L_CAD58.step')).val()
        m=mesh(s);parts[k]=grid(m.vertices,m.faces,lo,shape)
    a=np.logical_or.reduce(list(parts.values()))
    d=distance_transform_edt(~a,sampling=h)
    # Lateral-facing body boundary only: sample first exposed point along X.
    sections=[]
    for iz in range(shape[2]):
        z=lo[2]+iz*h
        if not 29<=z<=71:continue
        gaps=[]
        for iy in range(shape[1]):
            hits=np.flatnonzero(b[:,iy,iz])
            if not len(hits):continue
            ix=hits[0];x=lo[0]+ix*h
            if x>-28:continue
            armor=np.flatnonzero(a[:ix,iy,iz])
            if len(armor):gaps.append((ix-armor[-1]-1)*h)
        if gaps:sections.append(dict(z_mm=z,rays=len(gaps),median_gap_mm=float(np.median(gaps)),p90_gap_mm=float(np.percentile(gaps,90)),within_1mm_fraction=float(np.mean(np.asarray(gaps)<=1))))
    report=dict(revision='CAD59',source='CAD58',physical_approval=False,sections=sections,limitations=['Directional lateral rays only; uncovered rays omitted; not a complete anatomical fit test','No geometry modified','No extraction or mechanical validation'])
    out.mkdir(exist_ok=True);(out/'study.json').write_text(json.dumps(report,indent=2))
    print(json.dumps(report,indent=2))
if __name__=='__main__':main()
