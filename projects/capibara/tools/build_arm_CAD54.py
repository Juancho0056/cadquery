"""CAD54: first local gold cavity edit in the complete stable arm assembly."""
import argparse,json
from pathlib import Path
import numpy as np
import cadquery as cq
import trimesh
from build_arm_CAD12 import build_wrist,build_gold,build_shoulder,refine,raycheck
from build_glove_CAD13 import build as glove
from cad52_gold_base import build as prior_base
from build_arm_CAD47 import mesh
from cad07_body_reference import body
from build_torso_CAD25 import grid

def main():
    p=argparse.ArgumentParser();p.add_argument('--build',action='store_true');args=p.parse_args()
    project=Path(__file__).resolve().parent.parent;out=project/'generated/CAD54'
    if args.build and out.exists():raise FileExistsError(out)
    old={k:refine(k,f()) for k,f in [('wrist',build_wrist),('gold',build_gold),('shoulder',build_shoulder)]}
    old['glove']=glove()
    prior=refine('gold',build_gold(prior_base()))
    # Extend only the existing gold shell edge, not the magnet collar.
    # The actual shoulder solid is the cutting reference.
    def box(x0,x1,y0,y1,z0,z1):
        return cq.Solid.makeBox(x1-x0,y1-y0,z1-z0,cq.Vector(x0,y0,z0))
    edge=prior.intersect(box(-50,-41,-12,12,55.8,58.4))
    # Preserve the upper seat and its access corridor.
    seat=cq.Solid.makeCylinder(5.0,12,cq.Vector(-37,-3.5,53),cq.Vector(0,0,1))
    extension=edge.translate((0,0,1.2)).cut(seat)
    neighbor=old['shoulder']
    # Conservative sampled offset cutter; exact distance is checked separately.
    cutters=[neighbor.translate((dx,dy,dz)) for dx,dy,dz in
             [(0,0,0),(.4,0,0),(-.4,0,0),(0,.4,0),(0,-.4,0),(0,0,.4),(0,0,-.4)]]
    for t in cutters:extension=extension.cut(t)
    candidate=prior.fuse(extension).clean()
    added=candidate.cut(prior)
    interface_gap=added.distance(neighbor) if added.Volume()>1e-7 else None
    refs=body(project/'master')
    lo=(-65,-20,18);shape=(201,161,241)
    def vox(m):return grid(m.vertices,m.faces,lo,shape)
    before=mesh(old['gold']);after=mesh(candidate)
    b=vox(before);a=vox(after);new=a&~b
    forbidden=np.zeros(shape,dtype=bool)
    for v,f in refs.values():forbidden|=grid(v,f,lo,shape)
    from scipy.ndimage import distance_transform_edt
    clearance=distance_transform_edt(~forbidden,sampling=.25)
    report={'revision':'CAD54','physical_approval':False,'edit':'upper gold edge extension trimmed against actual shoulder',
            'added_mm3':candidate.Volume()-old['gold'].Volume(),
            'new_interface_gap_mm':interface_gap,
            'increment_from_CAD52_mm3':candidate.Volume()-prior.Volume(),
            'removed_from_CAD52_mm3':prior.cut(candidate).Volume(),
            'removed_mm3':old['gold'].cut(candidate).Volume(),
            'valid':candidate.isValid() and len(candidate.Solids())==1,
            'watertight':bool(after.is_watertight),
            'new_body_overlap':int((new&forbidden).sum()),
            'new_min_clearance_mm':float(clearance[new].min()) if new.any() else None,
            'neighbor_overlap_mm3':{k:candidate.intersect(s).Volume() for k,s in old.items() if k!='gold'}}
    try:report['magnet_rays']=raycheck('gold',before,after)
    except Exception as e:report['magnet_error']=str(e)
    report['static_candidate']=bool(report['valid'] and report['watertight'] and report['added_mm3']>0 and report['removed_mm3']<1e-5 and report['removed_from_CAD52_mm3']<1e-5 and report['increment_from_CAD52_mm3']>0 and not report['new_body_overlap'] and report['new_min_clearance_mm'] is not None and report['new_min_clearance_mm']>=.5 and max(report['neighbor_overlap_mm3'].values())<1e-6 and 'magnet_error' not in report and interface_gap is not None and .3<=interface_gap<=.8)
    report['limitations']=['Upper interface only; translated cutters approximate clearance, exact minimum distance checked; lower interface unchanged','Exterior visual inspection and extraction pending','No print approval']
    print(json.dumps(report,indent=2))
    if not args.build:return
    out.mkdir(parents=True)
    (out/'study.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    colors={'gold':[220,170,40,255],'wrist':[180,45,45,255],'shoulder':[180,45,45,255],'glove':[180,45,45,255]}
    for label,g in [('baseline',old['gold']),('prior_CAD52',prior),('candidate',candidate)]:
        scene=trimesh.Scene()
        for k,s in old.items():
            m=mesh(g if k=='gold' else s);m.visual.face_colors=colors[k];scene.add_geometry(m,node_name=k,geom_name=k)
        scene.export(str(out/(label+'_armor.glb')))
        for k in ('Body_upper','Hand_L'):
            v,f=refs[k];m=trimesh.Trimesh(v,f,process=False);m.visual.face_colors=[190,170,145,255];scene.add_geometry(m,node_name=k,geom_name=k)
        scene.export(str(out/(label+'_assembled.glb')))
    cq.exporters.export(candidate,str(out/'INSPECT_gold_L_CAD54.step'))
if __name__=='__main__':main()
