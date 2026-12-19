"""CAD42 local boot seats. Candidate only; confirm actual magnet center and polarity."""
import argparse,json,tempfile,shutil
from pathlib import Path
import numpy as np
import trimesh
from scipy.spatial import cKDTree
from cad07_body_reference import body,npz
from build_boot_CAD33 import checked_mesh,locator,hits
from build_base_CAD33 import CENTERS,SOLE_DATUM,COVER_SEAT_DEPTH,MAGNET_SEAT_DEPTH
from build_head_assembly_CAD36 import write_indexed_3mf,read_indexed_3mf,intersection_volume

R=3.1
DEPTH=2.95
WALL=1.6
OUTER=4.7
def cylinder(x,y,r,lo,hi):
    m=trimesh.creation.cylinder(radius=r,height=hi-lo,sections=96)
    m.apply_translation([x,y,(lo+hi)/2])
    return m

def validate(m):
    return checked_mesh(m.vertices,m.faces)

def build(old,foot,xy):
    x,y=map(float,xy)
    fl=locator(foot.vertices,foot.faces)
    bl=locator(old.vertices,old.faces)
    top_lower=SOLE_DATUM+COVER_SEAT_DEPTH+MAGNET_SEAT_DEPTH
    center=hits(fl,x,y)
    if len(center)!=2:raise ValueError('Foot center ambiguous')
    top=center[0]-.15
    floor=top-DEPTH
    if floor-top_lower<WALL:raise ValueError('Insufficient separation')
    samples=[]
    for r in (0,1,2,2.9,3.1,3.5,4.0,4.6):
        for a in np.linspace(0,2*np.pi,48,endpoint=False):
            xx,yy=x+r*np.cos(a),y+r*np.sin(a)
            q=hits(bl,xx,yy)
            if len(q)!=2:raise ValueError('Ambiguous boot interval')
            samples.append(q)
    root=min(q[-1] for q in samples)-.5
    root=min(root,floor-.5)
    if root<top_lower+WALL:raise ValueError('Boss root too low')
    boss=cylinder(x,y,OUTER,root,top)
    cutter=cylinder(x,y,R,floor,max(old.bounds[1,2],top)+1)
    merged=validate(trimesh.boolean.union([old,boss],engine='manifold'))
    result=validate(trimesh.boolean.difference([merged,cutter],engine='manifold'))
    if not np.allclose(result.bounds,old.bounds,atol=.001):raise ValueError('Exterior bounds changed')
    remote=(np.hypot(old.vertices[:,0]-x,old.vertices[:,1]-y)>OUTER+.05)|(old.vertices[:,2]<root-.05)
    deviation=float(cKDTree(result.vertices).query(old.vertices[remote])[0].max())
    if deviation>.001:raise ValueError('Remote surface changed: '+str(deviation))
    overlap=intersection_volume(result,foot)
    if overlap>.001:raise ValueError('Foot interference: '+str(overlap))
    loc=locator(result.vertices,result.faces)
    errors=[]
    for r in (0,1,2,2.9,3.0):
        for a in np.linspace(0,2*np.pi,48,endpoint=False):
            q=hits(loc,x+r*np.cos(a),y+r*np.sin(a))
            if len(q)!=2:raise ValueError('Pocket interval invalid')
            errors.append(abs(q[-1]-floor))
    if max(errors)>.02:raise ValueError('Pocket floor mismatch')
    return result,dict(center_xy_mm=[x,y],seat_top_z=top,seat_floor_z=floor,minimum_axial_separation_mm=floor-top_lower,remote_deviation_mm=deviation,foot_overlap_mm3=overlap,pocket_floor_error_mm=max(errors),volume_delta_mm3=float(result.volume-old.volume))

def main():
    project=Path(__file__).resolve().parent.parent
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output',type=Path,default=project/'generated'/'CAD42')
    p.add_argument('--left',nargs=2,type=float)
    p.add_argument('--right',nargs=2,type=float)
    args=p.parse_args()
    source=project/'generated'/'CAD33'
    manifest=json.loads((source/'manifest.json').read_text(encoding='utf-8'))
    refs=body(project/'master')
    report=dict(revision='CAD42',baseline='CAD33',physical_approval=False,sides={})
    if args.output.exists():raise FileExistsError(args.output)
    with tempfile.TemporaryDirectory(dir=source.parent) as tmp:
        folder=Path(tmp)
        for side,override in [('L',args.left),('R',args.right)]:
            n=manifest['boot_assets'][side]
            old=checked_mesh(*npz(source/(n+'.npz'),manifest['assets'][n]['sha256']))
            foot=trimesh.Trimesh(*refs['Foot_'+side],process=False)
            xy=override if override is not None else foot.bounds.mean(axis=0)[:2]
            result,info=build(old,foot,xy)
            info['center_source']='explicit' if override is not None else 'foot bounds center; verify actual magnet alignment'
            report['sides'][side]=info
            name='Bota_'+side+'_CAD42'
            np.savez_compressed(folder/(name+'.npz'),vertices=result.vertices,faces=result.faces)
            result.export(folder/(name+'.stl'))
            f=folder/(name+'.3mf')
            write_indexed_3mf(f,result,name)
            restored=validate(read_indexed_3mf(f))
            if len(restored.faces)!=len(result.faces) or not np.allclose(restored.bounds,result.bounds,atol=.001):raise ValueError('3MF roundtrip failed')
        report['status']='geometric candidate; verify magnet alignment and physical fit before printing'
        (folder/'audit.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
        shutil.copytree(folder,args.output)
    print(json.dumps(report,indent=2))
if __name__=='__main__':main()
