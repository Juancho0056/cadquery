"""CAD60: body-guided continuous cavity adjustments, guarded against CAD58."""
import argparse,json
from pathlib import Path
import cadquery as cq
import numpy as np
import trimesh
from scipy.ndimage import distance_transform_edt
from build_arm_CAD12 import refine,raycheck
from cad49_wrist import build as wrist
from cad49_shoulder import build as shoulder
from build_arm_CAD47 import mesh
from cad07_body_reference import body
from build_torso_CAD25 import grid

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--build',action='store_true');args=ap.parse_args()
    g=Path(__file__).resolve().parent.parent/'generated';out=g/'CAD60'
    if out.exists():raise FileExistsError(out)
    parts={k:cq.importers.importStep(str(g/'CAD58'/f'INSPECT_{k}_L_CAD58.step')).val() for k in ('shoulder','gold','wrist','glove')}
    lo=(-65,-20,18);shape=(201,161,241);h=.25
    def vox(m):return grid(m.vertices,m.faces,lo,shape)
    b=np.zeros(shape,bool)
    for v,f in body(g.parent/'master').values():b|=grid(v,f,lo,shape)
    d=distance_transform_edt(~b,sampling=h)
    report={'revision':'CAD60','physical_approval':False,'trials':[]}
    for role,build in [('shoulder',shoulder),('wrist',wrist)]:
        old=parts[role];before=mesh(old);base=refine(role,build(0));oldmask=vox(before)
        for delta in (1.,.75,.5,.25):
            r={'role':role,'delta_mm':delta,'accepted':False};report['trials'].append(r)
            try:
                # Exact difference of original parametric cavity variants: no voxel reconstruction.
                patch=refine(role,build(delta)).cut(base)
                for k,t in parts.items():
                    if k==role:continue
                    for offset in ((0,0,0),(.4,0,0),(-.4,0,0),(0,.4,0),(0,-.4,0),(0,0,.4),(0,0,-.4)):
                        if patch.Volume()>1e-7:patch=patch.cut(t.translate(offset))
                s=old.fuse(patch).clean()
                after=mesh(s);new=vox(after)&~oldmask
                r.update(added_mm3=s.Volume()-old.Volume(),removed_mm3=old.cut(s).Volume(),body_overlap=int((new&b).sum()),body_gap=float(d[new].min()) if new.any() else None,near_body_fraction=float(np.mean(d[new]<=2)) if new.any() else 0,neighbor_overlap={k:s.intersect(t).Volume() for k,t in parts.items() if k!=role})
                if not s.isValid() or len(s.Solids())!=1 or not after.is_watertight or r['added_mm3']<=1e-5 or r['removed_mm3']>1e-5 or r['body_overlap'] or r['body_gap'] is None or r['body_gap']<.5 or r['near_body_fraction']<.5 or max(r['neighbor_overlap'].values())>1e-6:raise ValueError('Geometry or anatomical relevance gate')
                r['magnet_rays']=raycheck(role,before,after)
                parts[role]=s;r['accepted']=True;break
            except Exception as e:r['reason']=str(e)
    report['limitations']=['Original cavity profile differences only; no new external envelope intended','Body proximity sampled, not proof of support or extraction','Gold and glove unchanged; rejected trials retain CAD58']
    print(json.dumps(report,indent=2))
    if args.build:
        out.mkdir(parents=True)
        (out/'study.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
        scene=trimesh.Scene()
        for k,t in parts.items():
            m=mesh(t);m.visual.face_colors=[220,170,40,255] if k=='gold' else [180,45,45,255];scene.add_geometry(m,node_name=k,geom_name=k)
            cq.exporters.export(t,str(out/f'INSPECT_{k}_L_CAD60.step'))
        scene.export(str(out/'candidate_armor.glb'))
if __name__=='__main__':main()
