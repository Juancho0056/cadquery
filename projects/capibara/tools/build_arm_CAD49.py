"""CAD49: direct cavity parameter adjustment; bounded trial, no print approval."""
import argparse,json
from pathlib import Path
from itertools import combinations
import numpy as np
import cadquery as cq
from cad49_wrist import build as wrist
from cad49_shoulder import build as shoulder
from cad49_gold import build as gold
from build_arm_CAD12 import build_wrist,build_gold,build_shoulder,refine,raycheck
from build_glove_CAD13 import build as glove
from build_arm_CAD47 import mesh
from build_torso_CAD25 import grid
from cad07_body_reference import body

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--build',action='store_true');args=ap.parse_args()
    project=Path(__file__).resolve().parent.parent;out=project/'generated/CAD49_checked'
    if out.exists():raise FileExistsError(out)
    old={k:refine(k,f()) for k,f in [('wrist',build_wrist),('gold',build_gold),('shoulder',build_shoulder)]}
    old['glove']=glove()
    with np.load(project/'generated/CAD46_study/L_study.npz') as d:
        lo=d['origin'];b=d['body'].astype(bool);q={k:d['add_'+k].astype(bool) for k in ('wrist','gold','shoulder')}
    def vox(m):return grid(m.vertices,m.faces,lo,b.shape)
    bm={k:mesh(s) for k,s in old.items()};masks={k:vox(m) for k,m in bm.items()}
    for v,f in body(project/'master').values():b|=grid(v,f,lo,b.shape)
    from scipy.ndimage import distance_transform_edt
    clearance=distance_transform_edt(~b,sampling=.25)
    def front_changes(a,base,axis,reverse=False):
        if reverse:a=np.flip(a,axis);base=np.flip(base,axis)
        return int(np.count_nonzero((a.any(axis=axis)!=base.any(axis=axis)) | (base.any(axis=axis)&(a.argmax(axis=axis)!=base.argmax(axis=axis)))))
    result=dict(old);report={'revision':'CAD49','physical_approval':False,'parts':{}}
    for k,f in [('shoulder',shoulder),('gold',gold),('wrist',wrist)]:
        zero=refine(k,f(0))
        if zero.cut(old[k]).Volume()>1e-5 or old[k].cut(zero).Volume()>1e-5:raise ValueError('Zero parameter baseline mismatch '+k)
        trials=[]
        for delta in (1.0,.75,.5,.25):
            r={'delta_mm':delta};trials.append(r)
            try:
                s=refine(k,f(delta));m=mesh(s);a=vox(m);new=a&~masks[k]
                r['added_mm3']=s.Volume()-old[k].Volume()
                r['body_overlap']=int((a&b).sum())
                r['outside_screened_region']=int((new&~q[k]).sum())
                if not s.isValid() or len(s.Solids())!=1 or not m.is_watertight:raise ValueError('invalid solid')
                if r['added_mm3']<=0 or old[k].cut(s).Volume()>1e-5:raise ValueError('baseline material changed')
                r['new_min_body_clearance_mm']=float(clearance[new].min()) if new.any() else None
                r['outer_front_changed_rays']=front_changes(a,masks[k],0)
                r['side_changed_rays']=[front_changes(a,masks[k],1),front_changes(a,masks[k],1,True)]
                bb=s.BoundingBox();ob=old[k].BoundingBox()
                r['bounds_change_mm']=max(abs(getattr(bb,n)-getattr(ob,n)) for n in ('xmin','xmax','ymin','ymax','zmin','zmax'))
                if r['body_overlap'] or (new.any() and clearance[new].min()<.5):raise ValueError('sampled body clearance')
                if r['bounds_change_mm']>1e-5 or r['outer_front_changed_rays']:raise ValueError('sampled exterior changed')
                # CAD46 and side rays are diagnostic, not a complete exterior classification.
                if any(s.intersect(t).Volume()>1e-6 for j,t in result.items() if j!=k):raise ValueError('neighbor overlap')
                raycheck(k,bm[k],m)
                result[k]=s;r['accepted']=True;break
            except Exception as e:r['accepted']=False;r['reason']=str(e)
        report['parts'][k]=trials
    report['status']='parameter trial only; side exterior, extraction and seam continuity pending'
    report['limitations']=['Exterior screen: bounds and sampled lateral outward (-X) rays only; side ray changes diagnostic','CAD46 coverage informational','Left only; no print approval']
    print(json.dumps(report,indent=2))
    if args.build:
        out.mkdir();(out/'study.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
        for k,s in result.items():
            if s is old[k]:continue
            cq.exporters.export(s,str(out/(k+'_L_CAD49.step')))
            cq.exporters.export(s,str(out/(k+'_L_CAD49.stl')),tolerance=.035,angularTolerance=.1)
if __name__=='__main__':main()
