"""CAD58: cumulative assembly, independent guarded wrist and gold repairs."""
import argparse,json,subprocess,sys
from pathlib import Path
import cadquery as cq
import numpy as np
import trimesh
from scipy.ndimage import distance_transform_edt
from build_arm_CAD12 import build_wrist,build_gold,refine,raycheck
from build_glove_CAD13 import build as glove
from build_arm_CAD47 import mesh
from cad07_body_reference import body
from build_torso_CAD25 import grid
from build_wrist_CAD08 import loft,prism_xz
from build_arm_union_CAD07 import oval_loft,outline
from cad52_gold_base import build as gold_base

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--build',action='store_true');args=ap.parse_args()
    project=Path(__file__).resolve().parent.parent;g=project/'generated';out=g/'CAD58'
    if out.exists():raise FileExistsError(out)
    def step(rev,role):return cq.importers.importStep(str(g/rev/f'INSPECT_{role}_L_{rev}.step')).val()
    shoulder_rev='CAD55'
    if (g/'CAD57/study.json').exists() and json.loads((g/'CAD57/study.json').read_text())['static_candidate'] and (g/'CAD57/INSPECT_shoulder_L_CAD57.step').exists():shoulder_rev='CAD57'
    parts={'shoulder':step(shoulder_rev,'shoulder'),'gold':step('CAD56','gold'),'wrist':refine('wrist',build_wrist()),'glove':glove()}
    lo=(-65,-20,18);shape=(201,161,241)
    def vox(m):return grid(m.vertices,m.faces,lo,shape)
    forbidden=np.zeros(shape,dtype=bool)
    for v,f in body(project/'master').values():forbidden|=grid(v,f,lo,shape)
    clearance=distance_transform_edt(~forbidden,sampling=.25)
    report={'revision':'CAD58','shoulder_source':shoulder_rev,'physical_approval':False,'trials':[]}
    def attempt(role,region,label,axis):
        old=parts[role];r={'role':role,'operation':label,'accepted':False};report['trials'].append(r)
        try:
            patch=region.cut(old)
            for k,t in parts.items():
                if k==role:continue
                for travel in (0,1,2,4,6,10):
                    for dx,dy,dz in ((0,0,0),(.4,0,0),(-.4,0,0),(0,.4,0),(0,-.4,0),(0,0,.4),(0,0,-.4)):
                        if patch.Volume()>1e-7:patch=patch.cut(t.translate((dx+axis[0]*travel,dy+axis[1]*travel,dz+axis[2]*travel)))
            if patch.Volume()<=1e-7:raise ValueError('No recoverable material')
            # Discard floating fragments, retain only material connected to original.
            s=old
            for fragment in patch.Solids():
                trial=s.fuse(fragment).clean()
                if len(trial.Solids())==1 and trial.isValid():s=trial
            before=mesh(old);after=mesh(s);new=vox(after)&~vox(before)
            r.update(added_mm3=s.Volume()-old.Volume(),removed_mm3=old.cut(s).Volume(),body_overlap=int((new&forbidden).sum()),body_gap=float(clearance[new].min()) if new.any() else None,neighbor_overlap={k:s.intersect(t).Volume() for k,t in parts.items() if k!=role})
            if not s.isValid() or len(s.Solids())!=1 or not after.is_watertight or r['added_mm3']<=1e-5 or r['removed_mm3']>1e-5 or r['body_overlap'] or r['body_gap'] is None or r['body_gap']<.5 or max(r['neighbor_overlap'].values())>1e-6:raise ValueError('Static geometry gate')
            r['magnet_rays']=raycheck(role,before,after)
            parts[role]=s;r['accepted']=True
        except Exception as e:r['reason']=str(e)
    # Restore only the original skirt material removed by the historical hand relief.
    from build_arm_union_CAD07 import loft as gold_loft
    skirt=gold_loft([(39.1,outline(-47.7,-38.0,-9.3,9.0)),(40.5,outline(-48.5,-36.2,-9.6,9.5)),(42.,outline(-48.4,-35.3,-10.0,9.8)),(43.2,outline(-48.5,-34.6,-10.5,10.0))])
    relief=oval_loft([(38.6,-39.4,3.1,4.9,4.5),(40.8,-39.4,3.1,4.9,4.5),(42.,-39.4,3.1,3.2,3.2),(43.4,-39.4,3.1,2.,2.)])
    attempt('gold',skirt.intersect(relief),'historical semicircular relief recovery',(0,0,-1))
    # Recover a bounded portion of the original wrist relief, using gold as cutter.
    # Intersect with original outer loft and original relief, never extend silhouette.
    outline_w=[(-58,-4.8),(-57.6,-5.3),(-55.5,-5.8),(-54.3,-8.8),(-51.1,-11.1),(-46,-11.6),(-42,-11.6),(-37.4,-8.8),(-36.4,-6.2),(-36.4,6.2),(-37.4,8.6),(-41.3,10.9),(-49.5,10.9),(-53.4,8.1),(-55.0,5.8),(-57.6,5.3),(-58,4.8)]
    center=np.array([-47.,-.3]);pts=np.asarray(outline_w)
    outer=loft([(26,(center+(pts-center)*.89).tolist()),(31,outline_w),(50.7,outline_w),(51.4,(center+(pts-center)*.94).tolist())])
    outer=outer.cut(prism_xz([(-54,51.4),(-25,51.4-.75*29),(-25,65),(-54,65)]))
    relief=prism_xz([(-35,37.0),(-49.8,38.6),(-50.55,39.4),(-50.7,46.0),(-52.0,53),(-25,53),(-25,37.0)])
    band=cq.Solid.makeBox(14,24,7,cq.Vector(-54,-12,38))
    attempt('wrist',outer.intersect(relief).intersect(band),'upper wrist wall against assembled gold',(0,0,1))
    report['limitations']=['Sampled axial paths are not certified extraction paths','No anatomical continuity or mechanical stability approval','Rejected changes are not exported']
    print(json.dumps(report,indent=2))
    if args.build:
        out.mkdir(parents=True)
        (out/'study.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
        scene=trimesh.Scene()
        for k,t in parts.items():
            m=mesh(t);m.visual.face_colors=[220,170,40,255] if k=='gold' else [180,45,45,255];scene.add_geometry(m,node_name=k,geom_name=k)
            cq.exporters.export(t,str(out/f'INSPECT_{k}_L_CAD58.step'))
        scene.export(str(out/'candidate_armor.glb'))
if __name__=='__main__':main()
