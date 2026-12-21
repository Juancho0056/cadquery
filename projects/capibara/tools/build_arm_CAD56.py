"""CAD56: recover historical gold relief material only where assembly permits."""
import argparse,json
from pathlib import Path
import cadquery as cq
import numpy as np
import trimesh
from scipy.ndimage import distance_transform_edt
from build_arm_CAD12 import build_wrist,build_gold,refine,raycheck
from build_glove_CAD13 import build as glove
from cad56_gold_base import build as repaired_base
from build_arm_CAD47 import mesh
from cad07_body_reference import body
from build_torso_CAD25 import grid
def main():
    p=argparse.ArgumentParser();p.add_argument('--build',action='store_true');args=p.parse_args()
    project=Path(__file__).resolve().parent.parent;out=project/'generated/CAD56'
    gold=cq.importers.importStep(str(project/'generated/CAD54/INSPECT_gold_L_CAD54.step')).val()
    shoulder=cq.importers.importStep(str(project/'generated/CAD55/INSPECT_shoulder_L_CAD55.step')).val()
    neighbors={'shoulder':shoulder,'wrist':refine('wrist',build_wrist()),'glove':glove()}
    restored=refine('gold',build_gold(repaired_base()))
    patch=restored.cut(gold)
    # Only recover material within the historical shoulder relief region.
    patch=patch.intersect(cq.Solid.makeBox(12,12,9,cq.Vector(-37,-17,50)))
    for t in neighbors.values():
        for dx,dy,dz in ((0,0,0),(.4,0,0),(-.4,0,0),(0,.4,0),(0,-.4,0),(0,0,.4),(0,0,-.4)):
            if patch.Volume()>1e-8:patch=patch.cut(t.translate((dx,dy,dz)))
    s=gold.fuse(patch).clean() if patch.Volume()>1e-8 else gold
    before=mesh(gold);after=mesh(s)
    refs=body(project/'master');lo=(-65,-20,18);shape=(201,161,241)
    def vox(m):return grid(m.vertices,m.faces,lo,shape)
    forbidden=np.zeros(shape,dtype=bool)
    for v,f in refs.values():forbidden|=grid(v,f,lo,shape)
    new=vox(after)&~vox(before);clearance=distance_transform_edt(~forbidden,sampling=.25)
    report={'revision':'CAD56','physical_approval':False,'added_mm3':s.Volume()-gold.Volume(),'removed_mm3':gold.cut(s).Volume(),'valid':s.isValid() and len(s.Solids())==1,'watertight':bool(after.is_watertight),'new_body_overlap':int((new&forbidden).sum()),'new_min_clearance_mm':float(clearance[new].min()) if new.any() else None,'neighbor_overlap_mm3':{k:s.intersect(t).Volume() for k,t in neighbors.items()}}
    try:report['magnet_rays']=raycheck('gold',before,after)
    except Exception as e:report['magnet_error']=str(e)
    report['static_candidate']=bool(report['valid'] and report['watertight'] and report['added_mm3']>0 and report['removed_mm3']<1e-5 and not report['new_body_overlap'] and report['new_min_clearance_mm'] is not None and report['new_min_clearance_mm']>=.5 and max(report['neighbor_overlap_mm3'].values())<1e-6 and 'magnet_error' not in report)
    report['limitations']=['Historical lateral relief only; semicircular hand clearance unchanged','Sampled clearance; extraction and visual inspection pending']
    print(json.dumps(report,indent=2))
    if not args.build:return
    out.mkdir(parents=True,exist_ok=False)
    (out/'study.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    scene=trimesh.Scene()
    for k,t in dict(neighbors,gold=s).items():
        m=mesh(t);m.visual.face_colors=[220,170,40,255] if k=='gold' else [180,45,45,255];scene.add_geometry(m,node_name=k,geom_name=k)
    scene.export(str(out/'candidate_armor.glb'))
    cq.exporters.export(s,str(out/'INSPECT_gold_L_CAD56.step'))
if __name__=='__main__':main()
