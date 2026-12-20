"""CAD48: ruled anatomical wall strips, fitted to CAD46 facing regions.
Experimental left-arm candidate; no print approval.
"""
import argparse,json
from pathlib import Path
import numpy as np
import cadquery as cq
from scipy.ndimage import distance_transform_edt
from itertools import combinations
from build_arm_CAD47 import mesh
from build_arm_CAD12 import build_wrist,build_gold,build_shoulder,refine,raycheck
from build_glove_CAD13 import build as glove
from build_torso_CAD25 import grid,SPACING
from cad07_body_reference import body

def runs(mask):
    ix=np.flatnonzero(mask)
    return [x for x in np.split(ix,np.where(np.diff(ix)>1)[0]+1) if len(x)]

def strips(q,base,lo,h,axis):
    # Each strip follows a row of the cavity across consecutive Z sections.
    Q=np.moveaxis(q,axis,0);B=np.moveaxis(base,axis,0)
    other=1-axis
    for j in range(1,Q.shape[1]-1,2):
        for sign in (-1,1):
            track=[]
            def finish(t):
                if len(t)<4:return None
                wires=[]
                for z,inner,outer in t:
                    pts=[]
                    for u,v in [(inner,j-.75),(outer,j-.75),(outer,j+.75),(inner,j+.75)]:
                        p=lo.copy();p[axis]+=u*h;p[other]+=v*h;p[2]+=z*h
                        pts.append(cq.Vector(*p))
                    wires.append(cq.Wire.makePolygon(pts,close=True))
                return cq.Solid.makeLoft(wires,True)
            for z in range(Q.shape[2]):
                opts=[]
                for r in runs(Q[:,j,z]):
                    edge=int(r[-1] if sign==1 else r[0])
                    inner=int(r[0] if sign==1 else r[-1])
                    target=edge+sign
                    if 0<=target<Q.shape[0] and B[target,j,z] and len(r)>=2:
                        opts.append((z,inner+sign*.4,target+sign*.65))
                chosen=min(opts,key=lambda x:abs(x[1]-track[-1][1])) if opts and track else (max(opts,key=lambda x:abs(x[2]-x[1])) if opts else None)
                if chosen is None or (track and (abs(chosen[1]-track[-1][1])>3 or abs(chosen[2]-track[-1][2])>3)):
                    if len(track)>=4:yield track,finish
                    track=[]
                if chosen is not None:track.append(chosen)
            if len(track)>=4:yield track,finish

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--build',action='store_true');args=ap.parse_args()
    project=Path(__file__).resolve().parent.parent;root=project/'generated';out=root/'CAD48'
    if out.exists():raise FileExistsError(out)
    with np.load(root/'CAD46_study/L_study.npz') as d:
        lo=d['origin'];h=float(d['spacing']);b=d['body'].astype(bool)
        q={k:d['add_'+k].astype(bool) for k in ('shoulder','gold','wrist')}
    if h!=SPACING:raise ValueError('spacing mismatch')
    old={'shoulder':refine('shoulder',build_shoulder()),'gold':refine('gold',build_gold()),'wrist':refine('wrist',build_wrist()),'glove':glove()}
    def vox(m):return grid(m.vertices,m.faces,lo,b.shape)
    bm={k:mesh(s) for k,s in old.items()};masks={k:vox(m) for k,m in bm.items()}
    forbidden=b.copy()
    for v,f in body(project/'master').values():forbidden|=grid(v,f,lo,b.shape)
    clearance=distance_transform_edt(~forbidden,sampling=h)
    result=dict(old);report={'revision':'CAD48','physical_approval':False,'parts':{},'limitations':['Left only','Sampled exterior and magnetic rays only','Extraction and seam overlap not validated']}
    for k in q:
        s=old[k];accepted=0;rejected={};covered=np.zeros_like(b)
        def reject(reason):rejected[reason]=rejected.get(reason,0)+1
        # Permit only screened candidate material and original solid.
        allowed=q[k]|masks[k]
        for axis in (0,1):
            for track,make in strips(q[k],masks[k],lo,h,axis):
                try:
                    pad=make(track)
                    if pad is None or not pad.isValid():reject('invalid loft');continue
                    pv=vox(mesh(pad));new=pv&~masks[k]
                    if not (new&~covered).any():reject('redundant');continue
                    if (new&~allowed).any():reject('outside screened cavity');continue
                    if (new&(clearance<.5)).any():reject('body clearance');continue
                    if any((pv&masks[j]).any() for j in masks if j!=k):reject('neighbor overlap');continue
                    trial=s.fuse(pad).clean()
                    if not trial.isValid() or len(trial.Solids())!=1:reject('fusion');continue
                    tm=mesh(trial)
                    if not tm.is_watertight:reject('mesh');continue
                    tv=vox(tm)
                    if (tv&~allowed).any() or (masks[k]&~tv).any():reject('final occupancy');continue
                    try:raycheck(k,bm[k],tm)
                    except ValueError:reject('magnetic rays');continue
                    s=trial;covered|=new;accepted+=1
                except Exception as e:reject(type(e).__name__+': '+str(e)[:100])
        result[k]=s
        report['parts'][k]={'accepted_lofts':accepted,'rejections':rejected,'added_mm3':s.Volume()-old[k].Volume(),'candidate_coverage_percent':100*float((covered&q[k]).sum())/max(1,int(q[k].sum()))}
    for (k,s),(j,t) in combinations(result.items(),2):
        if s.intersect(t).Volume()>1e-6:raise ValueError('pair overlap '+k+'/'+j)
    report['status']='candidate only' if any(x['accepted_lofts'] for x in report['parts'].values()) else 'no candidate accepted'
    print(json.dumps(report,indent=2))
    if args.build:
        out.mkdir();(out/'study.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
        for k,r in report['parts'].items():
            if r['accepted_lofts']:
                cq.exporters.export(result[k],str(out/(k+'_L_CAD48.step')))
                cq.exporters.export(result[k],str(out/(k+'_L_CAD48.stl')),tolerance=.035,angularTolerance=.1)
if __name__=='__main__':main()
