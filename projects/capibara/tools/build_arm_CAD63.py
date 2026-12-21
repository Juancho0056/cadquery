"""CAD63 clean wrist shell: original outer design, new assembly-derived cavity."""
import argparse,json
from pathlib import Path
import cadquery as cq
import numpy as np
import trimesh
from scipy.ndimage import distance_transform_edt
from scipy.spatial import ConvexHull
from build_wrist_CAD08 import loft,prism_xz,cyl,cone
from build_arm_CAD12 import refine,build_wrist,raycheck
from build_arm_CAD47 import mesh
from cad07_body_reference import body
from build_torso_CAD25 import grid

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--build',action='store_true');args=ap.parse_args()
    project=Path(__file__).resolve().parent.parent;g=project/'generated';out=g/'CAD63'
    if out.exists():raise FileExistsError(out)
    def step(role):return cq.importers.importStep(str(g/'CAD62'/f'INSPECT_{role}_L_CAD62.step')).val()
    if not all((g/'CAD62'/f'INSPECT_{k}_L_CAD62.step').is_file() for k in ('shoulder','gold','wrist','glove')):
        raise SystemExit('CAD63 blocked: CAD62 has no accepted STEP assembly. Review CAD62/study.json.')
    parts={k:step(k) for k in ('shoulder','gold','wrist','glove')}
    old=parts['wrist'];gold=parts['gold']
    lo=(-65,-20,18);shape=(201,161,241);h=.25
    def vox(m):return grid(m.vertices,m.faces,lo,shape)
    b=np.zeros(shape,bool)
    for v,f in body(project/'master').values():b|=grid(v,f,lo,shape)
    occupied=b|vox(mesh(gold))|vox(mesh(parts['glove']))
    dist=distance_transform_edt(~occupied,sampling=h)
    outline=[(-58,-4.8),(-57.6,-5.3),(-55.5,-5.8),(-54.3,-8.8),(-51.1,-11.1),(-46,-11.6),(-42,-11.6),(-37.4,-8.8),(-36.4,-6.2),(-36.4,6.2),(-37.4,8.6),(-41.3,10.9),(-49.5,10.9),(-53.4,8.1),(-55.0,5.8),(-57.6,5.3),(-58,4.8)]
    center=np.array([-47.,-.3]);pts=np.asarray(outline)
    def scaled(s):return (center+(pts-center)*s).tolist()
    outer=loft([(26,scaled(.89)),(31,outline),(50.7,outline),(51.4,scaled(.94))])
    outer=outer.cut(prism_xz([(-70,15),(-25,15),(-25,28.75-.175*24),(-70,28.75-.175*(-21))]))
    outer=outer.cut(prism_xz([(-54,51.4),(-25,51.4-.75*29),(-25,65),(-54,65)]))
    # Fixed lower connector and magnet geometry retained as interface only.
    lower=old.intersect(cq.Solid.makeBox(40,40,8,cq.Vector(-65,-20,23)))
    report={'revision':'CAD63','physical_approval':False,'trials':[]}
    candidate=None
    for gap in (.5,.75,1.):
        r={'nominal_gap_mm':gap,'accepted':False};report['trials'].append(r)
        try:
            profiles=[]
            for z in np.arange(30,54.1,1):
                iz=round((z-lo[2])/h);xy=np.argwhere(dist[:,:,iz]<=gap)*h+np.array(lo[:2])
                xy=xy[(xy[:,0]>=-55)&(xy[:,1]>=-16)&(xy[:,1]<=16)]
                if len(xy)<3:raise ValueError(f'Missing assembly section {z}')
                hull=xy[ConvexHull(xy).vertices];center=hull.mean(axis=0);poly=[]
                for theta in np.arange(32)*2*np.pi/32:
                    u=np.array([np.cos(theta),np.sin(theta)]);hits=[]
                    for a,e in zip(hull,np.roll(hull,-1,axis=0)):
                        mat=np.column_stack((u,a-e))
                        if abs(np.linalg.det(mat))<1e-10:continue
                        t,q=np.linalg.solve(mat,a-center)
                        if t>=0 and -1e-8<=q<=1+1e-8:hits.append(t)
                    if not hits:raise ValueError('Invalid cavity ray')
                    poly.append(tuple(center+max(hits)*u))
                profiles.append((float(z),poly))
            s=outer.cut(loft(profiles)).fuse(lower).clean()
            # Preserve exact existing magnet collars by intersecting their local envelopes.
            for envelope in (cyl(4.45,8.7,(-44.5,-7.5,29.8),(0,0,1)),cyl(4.4,3.3,(-58.45,-.5,35.5),(1,0,0))):
                s=s.fuse(old.intersect(envelope)).clean()
            for t in (gold,parts['shoulder'],parts['glove']):
                for offset in ((0,0,0),(.4,0,0),(-.4,0,0),(0,.4,0),(0,-.4,0),(0,0,.4),(0,0,-.4)):
                    s=s.cut(t.translate(offset))
            s=s.cut(cyl(3.1,3.45,(-58.95,-.5,35.5),(1,0,0)),cone(3.35,3.1,.25,(-58.45,-.5,35.5),(1,0,0)),cyl(3.1,3.45,(-44.5,-7.5,39),(0,0,-1)),cone(3.35,3.1,.25,(-44.5,-7.5,38.5),(0,0,-1))).clean()
            m=mesh(s);a=vox(m)
            r.update(volume_mm3=s.Volume(),body_overlap=int((a&b).sum()),neighbor_overlap={k:s.intersect(t).Volume() for k,t in parts.items() if k!='wrist'},added_mm3=s.cut(old).Volume(),removed_mm3=old.cut(s).Volume())
            if not s.isValid() or len(s.Solids())!=1 or not m.is_watertight or r['body_overlap'] or max(r['neighbor_overlap'].values())>1e-6:raise ValueError('Static gate')
            r['magnet_rays']=raycheck('wrist',mesh(old),m)
            r['accepted']=True;candidate=s;break
        except Exception as e:r['reason']=str(e)
    report['limitations']=['CAD62 accepted STEP required','Original outer design stations retained but exterior panel equivalence not certified','Convex cavity and sampled collision checks; extraction and wall thickness pending']
    print(json.dumps(report,indent=2))
    if args.build:
        out.mkdir(parents=True);(out/'study.json').write_text(json.dumps(report,indent=2))
        if candidate is None:return
        parts['wrist']=candidate;scene=trimesh.Scene()
        for k,t in parts.items():
            m=mesh(t);m.visual.face_colors=[220,170,40,255] if k=='gold' else [180,45,45,255];scene.add_geometry(m,node_name=k,geom_name=k)
            cq.exporters.export(t,str(out/f'INSPECT_{k}_L_CAD63.step'))
        scene.export(str(out/'candidate_armor.glb'))
if __name__=='__main__':main()
