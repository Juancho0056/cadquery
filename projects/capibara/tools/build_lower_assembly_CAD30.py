#!/usr/bin/env python3
"""CAD30: restore both original red boots; preserve CAD29 belt and all torso assets."""
import argparse,hashlib,json,tempfile,shutil
from pathlib import Path
import numpy as np
import trimesh
from cad07_body_reference import body,npz
from build_lower_assembly_CAD28 import BOOT_HASHES
from build_torso_CAD25 import grid,SPACING

def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def screen(m,refs):
    lo=np.floor((m.bounds[0]-.5)/SPACING)*SPACING
    shape=tuple((np.ceil((m.bounds[1]+.5-lo)/SPACING)).astype(int)+1)
    A=grid(m.vertices,m.faces,lo,shape);result={}
    for label,(v,f) in refs.items():
        disjoint=bool(np.any(v.max(0)<m.bounds[0]) or np.any(v.min(0)>m.bounds[1]))
        count=0 if disjoint else int((A&grid(v,f,lo,shape)).sum())
        result[label]={'method':'disjoint bounds' if disjoint else 'grid','overlap_points':count}
        if count:raise ValueError('Original boot sampled overlap: '+label)
    return result

def main(project,out):
    if out.exists():raise FileExistsError(out)
    old=project/'generated'/'CAD29'
    prev=json.loads((old/'manifest.json').read_text(encoding='utf-8'))
    if (prev.get('revision'),prev.get('back_revision'),prev.get('chest_revision'))!=('CAD29','CAD25','CAD22'):raise ValueError('Wrong baseline')
    assets=dict(prev['assets']);refs=body(project/'master')
    for k,n in prev['left_assets'].items():refs[n]=npz(project/'generated'/('CAD13' if k=='glove' else 'CAD12')/(n+'.npz'),assets[n]['sha256'])
    for n in prev['right_assets'].values():refs[n]=npz(project/'generated'/'CAD14'/(n+'.npz'),assets[n]['sha256'])
    for n,rev in [(prev['chest_asset'],'CAD22'),(prev['back_asset'],'CAD25'),*[(n,'CAD25') for n in [*prev['fin_assets'].values(),*prev['cap_assets'].values()]]]:
        refs[n]=npz(project/'generated'/rev/(n+'.npz'),assets[n]['sha256'])
    for k in ('belt','yellow'):
        n=prev[k+'_asset'];refs[n]=npz(old/(n+'.npz'),assets[n]['sha256'])
    boots={side:npz(project/'master'/('Bota_'+side+'_ensamblaje.npz'),BOOT_HASHES['Bota_'+side+'_ensamblaje']) for side in ('L','R')}
    names={side:'Bota_'+side+'_CAD30' for side in boots}
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        folder=Path(tmp);checks={}
        for k in ('belt','yellow'):
            n=prev[k+'_asset']
            for ext in ('.npz','.stl'):shutil.copyfile(old/(n+ext),folder/(n+ext))
            if digest(folder/(n+'.npz'))!=assets[n]['sha256']:raise ValueError('Lower asset changed: '+n)
        for side,(v,f) in boots.items():
            n=names[side];source='Bota_'+side+'_ensamblaje'
            m=trimesh.Trimesh(v,f,process=False)
            if not m.is_watertight or not m.is_winding_consistent or m.volume<=0 or len(m.split(only_watertight=False))!=1 or np.any(m.area_faces<=0):raise ValueError('Invalid original boot '+side)
            other='R' if side=='L' else 'L'
            checks[side]=screen(m,{**refs,names[other]:boots[other]})
            p=folder/(n+'.npz')
            shutil.copyfile(project/'master'/(source+'.npz'),p)
            if digest(p)!=BOOT_HASHES[source]:raise ValueError('Original boot bytes changed')
            m.export(folder/(n+'.stl'))
            exported=trimesh.load(folder/(n+'.stl'),force='mesh')
            if not exported.is_watertight or not exported.is_winding_consistent or exported.volume<=0 or len(exported.faces)!=len(f):raise ValueError('Invalid STL roundtrip '+side)
            assets[n]={'sha256':digest(p),'vertices':len(v),'triangles':len(f),'volume_mm3':float(m.volume),'bounds_mm':m.bounds.tolist(),'source':source,'geometry_unchanged':True}
        info={**prev,'revision':'CAD30','boot_revision':'CAD30','status':'Both original boots restored, red material, nominal fit only; no print approval','assets':assets,'boot_assets':names,'boot_sampled_overlaps':checks,'boot_magnet_status':'Original cavities retained; actual retention not verified'}
        for key in ('boot_asset','boot_side','boot_paint_area_mm2'):info.pop(key,None)
        (folder/'manifest.json').write_text(json.dumps(info,indent=2),encoding='utf-8')
        out.mkdir(exist_ok=False)
        for p in folder.iterdir():shutil.move(str(p),str(out/p.name))
        print(json.dumps(info,indent=2))
if __name__=='__main__':
    project=Path(__file__).resolve().parent.parent
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,default=project/'generated'/'CAD30');main(project,p.parse_args().output)
