"""CAD57 first shoulder intervention; CAD54 remains immutable reference."""
import argparse,json
from pathlib import Path
import numpy as np
import cadquery as cq
import trimesh
from scipy.ndimage import distance_transform_edt
from build_arm_CAD12 import build_wrist,build_shoulder,refine,raycheck
from build_glove_CAD13 import build as glove
from cad57_shoulder import build as shoulder
from build_arm_CAD47 import mesh
from cad07_body_reference import body
from build_torso_CAD25 import grid
def main():
    p=argparse.ArgumentParser();p.add_argument('--build',action='store_true');args=p.parse_args()
    project=Path(__file__).resolve().parent.parent;out=project/'generated/CAD57'
    gold=cq.importers.importStep(str(project/'generated/CAD56/INSPECT_gold_L_CAD56.step')).val()
    old={'gold':gold,'shoulder':cq.importers.importStep(str(project/'generated/CAD55/INSPECT_shoulder_L_CAD55.step')).val(),'wrist':refine('wrist',build_wrist()),'glove':glove()}
    s=old['shoulder'].fuse(refine('shoulder',shoulder(gold))).clean()
    before=mesh(old['shoulder']);after=mesh(s)
    lo=(-65,-20,18);shape=(201,161,241)
    def vox(m):return grid(m.vertices,m.faces,lo,shape)
    refs=body(project/'master');forbidden=np.zeros(shape,dtype=bool)
    for v,f in refs.values():forbidden|=grid(v,f,lo,shape)
    new=vox(after)&~vox(before);clearance=distance_transform_edt(~forbidden,sampling=.25)
    added=s.cut(old['shoulder'])
    report={'revision':'CAD57','physical_approval':False,'added_mm3':added.Volume(),'removed_mm3':old['shoulder'].cut(s).Volume(),'valid':s.isValid() and len(s.Solids())==1,'watertight':bool(after.is_watertight),'new_body_overlap':int((new&forbidden).sum()),'new_min_clearance_mm':float(clearance[new].min()) if new.any() else None,'new_gold_gap_mm':added.distance(gold) if added.Volume()>1e-7 else None,'neighbor_overlap_mm3':{k:s.intersect(t).Volume() for k,t in old.items() if k!='shoulder'}}
    try:report['magnet_rays']=raycheck('shoulder',before,after)
    except Exception as e:report['magnet_error']=str(e)
    report['static_candidate']=bool(report['valid'] and report['watertight'] and report['added_mm3']>0 and report['removed_mm3']<1e-5 and not report['new_body_overlap'] and report['new_min_clearance_mm'] is not None and report['new_min_clearance_mm']>=.5 and max(report['neighbor_overlap_mm3'].values())<1e-6 and 'magnet_error' not in report and report['new_gold_gap_mm'] is not None and .3<=report['new_gold_gap_mm']<=.8)
    report['limitations']=['Expanded shoulder band; axial clearance sampled, extraction not certified','CAD56 gold retained; semicircular relief unchanged','Exterior visual inspection pending']
    print(json.dumps(report,indent=2))
    if not args.build:return
    out.mkdir(exist_ok=True,parents=True)
    (out/'study.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    if not report['static_candidate']:return
    scene=trimesh.Scene()
    for k,t in old.items():
        m=mesh(s if k=='shoulder' else t);m.visual.face_colors=[220,170,40,255] if k=='gold' else [180,45,45,255];scene.add_geometry(m,node_name=k,geom_name=k)
    scene.export(str(out/'candidate_armor.glb'))
    cq.exporters.export(s,str(out/'INSPECT_shoulder_L_CAD57.step'))
if __name__=='__main__':main()
