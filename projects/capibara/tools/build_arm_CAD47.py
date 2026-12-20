"""CAD47: analytic internal support candidates on the existing CAD12 solids.
No voxel-to-mesh reconstruction. Fail closed; no print approval.
"""
import json, argparse, tempfile
from pathlib import Path
import numpy as np
import cadquery as cq
import trimesh
from scipy.ndimage import label, distance_transform_edt
from build_arm_CAD12 import build_wrist,build_gold,build_shoulder,refine,raycheck
from build_glove_CAD13 import build as glove
from build_torso_CAD25 import grid,SPACING
from cad07_body_reference import body

def mesh(s):
    with tempfile.TemporaryDirectory() as t:
        p=Path(t)/'s.stl'
        cq.exporters.export(s,str(p),tolerance=.035,angularTolerance=.1)
        return trimesh.load(str(p),force='mesh')

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--build',action='store_true')
    args=p.parse_args()
    project=Path(__file__).resolve().parent.parent
    root=project/'generated'
    out=root/'CAD47'
    if out.exists():raise FileExistsError(out)
    with np.load(root/'CAD46_study/L_study.npz') as d:
        h=float(d['spacing']);lo=d['origin'];b=d['body'].astype(bool);a=d['armor'].astype(bool)
        candidates={k:d['add_'+k].astype(bool) for k in ('shoulder','gold','wrist')}
    if abs(h-SPACING)>1e-9:raise ValueError('Grid spacing mismatch')
    old={'shoulder':refine('shoulder',build_shoulder()),'gold':refine('gold',build_gold()),'wrist':refine('wrist',build_wrist()),'glove':glove()}
    refs=body(project/'master')
    shape=b.shape
    def vox(m):return grid(m.vertices,m.faces,lo,shape)
    bm={k:mesh(s) for k,s in old.items()}
    masks={k:vox(m) for k,m in bm.items()}
    forbidden=b.copy()
    for v,f in refs.values():forbidden|=grid(v,f,lo,shape)
    report={'revision':'CAD47','physical_approval':False,'status':'analytic support trial; seam continuity not yet validated','parts':{}}
    result=dict(old)
    for k,q in candidates.items():
        s=old[k];allowed=q|masks[k]
        # Fit smooth circular analytic pads at the deepest candidate locations.
        # Pads must attach to the existing solid and remain inside the screened region.
        dist=distance_transform_edt(q,sampling=h)
        accepted=0;rejected=0
        for attempt in range(24):
            ix=np.unravel_index(dist.argmax(),shape)
            if dist[ix]<.45:break
            center=lo+h*np.array(ix)
            # Find nearest existing material and place an overlapping analytic sphere.
            _,indices=distance_transform_edt(~masks[k],sampling=h,return_indices=True)
            near=lo+h*indices[:,ix[0],ix[1],ix[2]]
            delta=near-center
            radius=float(np.linalg.norm(delta)+.35)
            if radius<=2.5:
                pad=cq.Solid.makeSphere(radius,cq.Vector(*center),angleDegrees1=-90,angleDegrees2=90)
                pm=mesh(pad);pv=vox(pm)
                if not (pv&~allowed).any() and not (pv&forbidden).any() and not any((pv&masks[j]).any() for j in masks if j!=k):
                    trial=s.fuse(pad).clean()
                    if trial.isValid() and len(trial.Solids())==1:
                        try:
                            raycheck(k,bm[k],mesh(trial))
                            s=trial;accepted+=1
                        except ValueError:rejected+=1
                    else:rejected+=1
                else:rejected+=1
            else:rejected+=1
            slices=tuple(slice(max(0,i-5),min(n,i+6)) for i,n in zip(ix,shape))
            dist[slices]=0
        result[k]=s
        report['parts'][k]={'accepted_pads':accepted,'rejected_pads':rejected,'added_mm3':s.Volume()-old[k].Volume()}
    for k,s in result.items():
        for j,t in result.items():
            if k<j and s.intersect(t).Volume()>1e-6:raise ValueError('Pair interference '+k+'/'+j)
    report['limitations']=['Local analytic pads only, not final continuous walls','Exterior preservation sampled only','Extraction and full magnet keepout pending','Left side only']
    print(json.dumps(report,indent=2))
    if args.build:
        out.mkdir()
        (out/'study.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
        for k,s in result.items():
            if k=='glove' or report['parts'][k]['accepted_pads']==0:continue
            cq.exporters.export(s,str(out/(k+'_L_CAD47.step')))
            cq.exporters.export(s,str(out/(k+'_L_CAD47.stl')),tolerance=.035,angularTolerance=.1)
if __name__=='__main__':main()
