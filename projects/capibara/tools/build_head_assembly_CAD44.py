"""CAD44: independent central magnetic variant of the refined CAD34 head.
CAD41 is untouched. No guessed nose magnet coordinates are accepted.
All dimensions are assembly millimetres.
"""
import argparse,json,hashlib,tempfile,shutil
from pathlib import Path
import numpy as np
import trimesh
from cad07_body_reference import body
from cad34_assembly import load
from cad32_magnet_audit import locator
from build_head_assembly_CAD35 import checked,geometry_check,local_data,intervals,cylinder
from build_head_assembly_CAD36 import data,checked_stage,intersection_volume,write_indexed_3mf,read_indexed_3mf
from build_head_assembly_CAD41 import frontal_relief
from build_head_CAD32 import mask_colors

R=3.1
DEPTH=2.95
FLOOR=1.2
RIM=1.6

def offsets(r):
    yield 0.,0.
    for radius in (r/2,r):
        for t in np.linspace(0,2*np.pi,48,endpoint=False):
            yield radius*np.cos(t),radius*np.sin(t)

def frame(center,axis):
    y=np.asarray(axis,dtype=float)
    if np.linalg.norm(y)<1e-8:raise ValueError('Zero axis')
    y/=np.linalg.norm(y)
    if y[1]<0:y=-y
    x=np.cross(y,[0.,0.,1.])
    if np.linalg.norm(x)<1e-6:raise ValueError('Axis not frontal')
    x/=np.linalg.norm(x)
    z=np.cross(x,y)
    t=np.eye(4);t[:3,:3]=np.column_stack((x,y,z));t[:3,3]=center
    return t

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--center',nargs=3,type=float,help='Measured exposed nose magnet face center, assembly XYZ')
    p.add_argument('--axis',nargs=3,type=float,help='Measured magnet normal, assembly XYZ')
    p.add_argument('--build',action='store_true')
    a=p.parse_args()
    project=Path(__file__).resolve().parent.parent
    prior=json.loads((project/'generated/CAD34/manifest.json').read_text())
    parts=load(project,prior);names=prior['head_assets']
    refs=body(project/'master')
    original={k:checked(trimesh.Trimesh(*parts[names[k]],process=False)) for k in ('mask','helmet')}
    report=dict(revision='CAD44',baseline='CAD34',functional_reference='CAD41',physical_approval=False,diameter_mm=2*R,depth_mm=DEPTH)
    if not a.center or not a.axis:
        # Report planar patches for inspection, not automatic identification.
        candidates=[]
        for name in ('Nose_mouth','Muzzle','Body_upper'):
            m=trimesh.Trimesh(*refs[name],process=False)
            for ids in m.facets:
                area=float(m.area_faces[ids].sum())
                if not 5<=area<=45:continue
                center=np.average(m.triangles_center[ids],axis=0,weights=m.area_faces[ids])
                normal=m.face_normals[ids[0]]
                if abs(center[0])>6 or center[1]>-25 or not 65<center[2]<95 or abs(normal[1])<.5:continue
                candidates.append(dict(part=name,center_mm=center.tolist(),normal=normal.tolist(),area_mm2=area))
        report.update(status='measure installed magnet face before build',planar_candidates=candidates)
        print(json.dumps(report,indent=2));return
    t=frame(a.center,a.axis)
    ml=locator(local_data(data(original['mask']),t))
    face=-.30
    root=[];outer=[]
    for dx,dz in offsets(R+RIM):
        q=intervals(ml,dx,dz)
        if not q:raise ValueError('Missing mask footprint')
        lo,hi=q[0]
        if hi-lo<.45:raise ValueError('Insufficient root thickness')
        if hi>face+.02:raise ValueError('Mask already extends past target seat face')
        root.append([dx,hi-min(.35,(hi-lo)/2),dz])
        outer.append(lo)
    for dx,dz in offsets(R-.05):
        q=intervals(ml,dx,dz)
        if not q or face-DEPTH-q[0][0]<FLOOR:raise ValueError('Insufficient exterior floor')
    # Convex hull bonds the curved interior to a flat magnet mouth.
    ring=[[ (R+RIM)*np.cos(v),face,(R+RIM)*np.sin(v)] for v in np.linspace(0,2*np.pi,96,endpoint=False)]
    boss=trimesh.convex.convex_hull(np.array(root+ring))
    boss.apply_transform(t)
    tool=cylinder(0,0,face-DEPTH,face+.2,R);tool.apply_transform(t)
    fused=checked(trimesh.boolean.union([original['mask'],boss],engine='manifold'))
    mask=checked(trimesh.boolean.difference([fused,tool],engine='manifold'))
    def verify(m):
        loc=locator(local_data(data(m),t))
        for dx,dz in offsets(R-.08):
            old=intervals(ml,dx,dz);new=intervals(loc,dx,dz)
            if not old or not any(abs(lo-old[0][0])<.025 and abs(hi-(face-DEPTH))<.025 and hi-lo>=FLOOR-.025 for lo,hi in new):
                raise ValueError('Seat floor or exterior changed')
        for dx,dz in offsets(R+RIM-.15):
            if dx*dx+dz*dz<R*R:continue
            if not any(abs(hi-face)<.025 for lo,hi in intervals(loc,dx,dz)):raise ValueError('Missing rim')
    verify(mask)
    result=dict(mask=mask,helmet=original['helmet'])
    obstacles={**refs,**{n:d for n,d in parts.items() if n not in (names['mask'],names['helmet'],prior['cover_asset'])}}
    try:report['removal']=geometry_check(result,obstacles)
    except ValueError as e:
        if not str(e).startswith('Removal blocked:'):raise
        result=frontal_relief(result,original,[],obstacles,report)
        report['removal']=geometry_check(result,obstacles)
    verify(result['mask'])
    for k,m in result.items():checked_stage(m,k,report)
    report.update(status='sampled geometry passed; physical trial pending',nose_magnet_center_mm=a.center,nose_magnet_axis=t[:3,1].tolist(),nominal_face_gap_mm=.30,assets={})
    if a.build:
        out=project/'generated/CAD44'
        if out.exists():raise FileExistsError(out)
        with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
            folder=Path(tmp)
            for k,m in result.items():
                name=('Casco' if k=='helmet' else 'Mascara')+'_CAD44'
                payload=dict(vertices=m.vertices,faces=m.faces)
                if k=='mask':
                    payload['materials']=mask_colors(m.vertices,m.faces)
                    if set(np.unique(payload['materials']))!={0,1}:raise ValueError('Eye materials lost')
                f=folder/(name+'.npz');np.savez_compressed(f,**payload)
                g=folder/(name+'.3mf');write_indexed_3mf(g,m,name)
                restored=checked(read_indexed_3mf(g))
                if not np.array_equal(restored.vertices,m.vertices) or not np.array_equal(restored.faces,m.faces):raise ValueError('3MF roundtrip mismatch')
                if k=='mask':verify(restored)
                report['assets'][name]=dict(sha256=hashlib.sha256(f.read_bytes()).hexdigest(),triangles=len(m.faces))
            (folder/'head_candidate.json').write_text(json.dumps(report,indent=2))
            out.mkdir()
            for f in folder.iterdir():shutil.move(str(f),str(out/f.name))
    print(json.dumps(report,indent=2))
if __name__=='__main__':main()
