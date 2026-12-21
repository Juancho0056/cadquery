"""CAD62 clean gold reconstruction: new loft, measured body cavity, fixed seats."""
import argparse,json
from pathlib import Path
import cadquery as cq
import numpy as np
import trimesh
from scipy.ndimage import distance_transform_edt
from scipy.spatial import ConvexHull
from build_arm_CAD12 import refine,build_wrist,raycheck
from build_glove_CAD13 import build as glove
from build_arm_CAD47 import mesh
from cad07_body_reference import body
from build_torso_CAD25 import grid
from build_arm_union_CAD06 import loft,outline,cyl,BODY_MOUTH,BODY_NORMAL

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--build',action='store_true');args=ap.parse_args()
    project=Path(__file__).resolve().parent.parent;g=project/'generated';out=g/'CAD62'
    if out.exists() and any(x.name!='study.json' for x in out.iterdir()):raise FileExistsError(out)
    def step(rev,role):return cq.importers.importStep(str(g/rev/f'INSPECT_{role}_L_{rev}.step')).val()
    shoulder=step('CAD55','shoulder');old=step('CAD56','gold')
    wrist=refine('wrist',build_wrist());hand=glove()
    lo=(-65,-20,18);shape=(201,161,241);h=.25
    def vox(m):return grid(m.vertices,m.faces,lo,shape)
    b=np.zeros(shape,bool)
    for v,f in body(project/'master').values():b|=grid(v,f,lo,shape)
    d=distance_transform_edt(~b,sampling=h)
    # New solid from the established exterior design stations, not a union with old gold.
    rows=[(39.1,outline(-47.7,-38,-9.3,9)),(40.5,outline(-48.5,-36.2,-9.6,9.5)),(43,outline(-48.7,-34.1,-11,10.3)),(46,outline(-48.9,-33.5,-10.7,10.3)),(49,outline(-47.8,-33,-9.4,10.1)),(53,outline(-46.5,-32.5,-8.8,9.9)),(56.7,outline(-45.4,-32,-8.5,9.8)),(58.4,outline(-44.3,-32.8,-7.6,7.9))]
    outer=loft(rows)
    # Preserve fixed magnetic collar envelopes; bores are recut after cavity.
    seats=[(np.array([-44.5,-7.5,38.7]),np.array([0,0,1]),5.5),(np.array([-37,-3.5,60.5]),np.array([0,0,-1]),4.5),(np.asarray(BODY_MOUTH),np.asarray(BODY_NORMAL),4.75)]
    report={'revision':'CAD62','physical_approval':False,'trials':[]}
    candidate=None
    for gap in (.75,1.,1.25):
        r={'body_nominal_gap_mm':gap,'accepted':False};report['trials'].append(r)
        try:
            # Continuous cavity from actual body sections. Inboard opening is deliberately retained.
            profiles=[]
            for z in np.arange(38,62.1,1):
                iz=round((z-lo[2])/h);pts=np.argwhere(d[:,:,iz]<=gap)
                pts=pts[(pts[:,0]*h+lo[0]>=-51)&(abs(pts[:,1]*h+lo[1])<=16)]
                if len(pts)<3:raise ValueError(f'Missing body section {z}')
                xy=pts*h+np.array(lo[:2]);xy=np.vstack([xy,[0,-16],[0,16]])
                hull=xy[ConvexHull(xy).vertices]
                # Equal angular samples ensure compatible loft wires.
                center=hull.mean(axis=0);ang=np.arange(32)*2*np.pi/32
                poly=[]
                for theta in ang:
                    u=np.array([np.cos(theta),np.sin(theta)]);hits=[]
                    for a,e in zip(hull,np.roll(hull,-1,axis=0)):
                        mat=np.column_stack((u,a-e))
                        if abs(np.linalg.det(mat))<1e-10:continue
                        t,q=np.linalg.solve(mat,a-center)
                        if t>=0 and -1e-8<=q<=1+1e-8:hits.append(t)
                    if not hits:raise ValueError('Invalid cavity ray')
                    poly.append(tuple(center+max(hits)*u))
                profiles.append((float(z),poly))
            cavity=loft(profiles)
            s=outer.cut(cavity)
            for p,n,length in seats:s=s.fuse(cyl(4.35,length,p,n)).clean()
            # Mold the upper and lower interface directly against assembled neighbors.
            for t in (shoulder,wrist,hand):
                for offset in ((0,0,0),(.4,0,0),(-.4,0,0),(0,.4,0),(0,-.4,0),(0,0,.4),(0,0,-.4)):
                    s=s.cut(t.translate(offset))
            # Preserve the entire reference ray corridor, including empty space
            # before the mouth and the complete floor. No subsequent bore recut.
            for p,n,length in seats:
                envelope=cyl(4.6,length+4.0,p-2*n,n)
                s=s.cut(envelope).fuse(old.intersect(envelope)).clean()
            m=mesh(s);a=vox(m);new=a&~vox(mesh(old))
            r.update(volume_mm3=s.Volume(),body_overlap=int((a&b).sum()),new_body_gap_mm=float(d[new].min()) if new.any() else None,neighbor_overlap={k:s.intersect(t).Volume() for k,t in [('shoulder',shoulder),('wrist',wrist),('glove',hand)]})
            if not s.isValid() or len(s.Solids())!=1 or not m.is_watertight or r['body_overlap'] or max(r['neighbor_overlap'].values())>1e-6:raise ValueError('Static gate')
            # Keep strict reference gate; additionally report actual ray deviations.
            from build_arm_CAD12 import locator,hit
            aa,bb=locator(mesh(old)),locator(m)
            diagnostics={}
            for i,(p,n,length) in enumerate(seats):
                n=np.asarray(n,dtype=float);u=np.cross(n,[0.,1.,0.]);u/=np.linalg.norm(u);v=np.cross(n,u)
                diffs=[]
                for radius in (0,1,2,2.8,3.55):
                    for theta in np.linspace(0,2*np.pi,32,endpoint=False):
                        q=p+radius*(np.cos(theta)*u+np.sin(theta)*v)-.1*n
                        x,y=hit(aa,q,n),hit(bb,q,n)
                        diffs.append(float(np.linalg.norm(x-y)))
                diagnostics[('lower','upper','body')[i]]=max(diffs)
            r['seat_ray_max_mm']=diagnostics
            r['magnet_rays']=raycheck('gold',mesh(old),m)
            r['accepted']=True;candidate=s;break
        except Exception as e:r['reason']=str(e)
    report['limitations']=['New exterior loft uses existing design stations; exact exterior equivalence not certified','Convex section cavity may over-clear concavities','Extraction and physical approval pending','Wrist remains reference for next reconstruction']
    print(json.dumps(report,indent=2))
    if args.build:
        out.mkdir(parents=True,exist_ok=True);(out/'study.json').write_text(json.dumps(report,indent=2))
        if candidate is None:return
        scene=trimesh.Scene()
        for k,t in [('shoulder',shoulder),('gold',candidate),('wrist',wrist),('glove',hand)]:
            m=mesh(t);m.visual.face_colors=[220,170,40,255] if k=='gold' else [180,45,45,255];scene.add_geometry(m,node_name=k,geom_name=k)
            cq.exporters.export(t,str(out/f'INSPECT_{k}_L_CAD62.step'))
        scene.export(str(out/'candidate_armor.glb'))
if __name__=='__main__':main()
