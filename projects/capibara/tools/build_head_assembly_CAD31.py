#!/usr/bin/env python3
"""CAD31: original-derived helmet and detachable mask candidate; keep CAD30 immutable."""
import argparse,hashlib,json,tempfile,shutil
from pathlib import Path
import numpy as np
import trimesh
from cad07_body_reference import body,npz
from build_lower_assembly_CAD30 import screen
from build_head_CAD31 import build,load_posed,ORIGINALS,PLANES,SOURCES
NAMES={'helmet':'Casco_CAD31','mask':'Mascara_CAD31','discL':'Disco_L_CAD31','discR':'Disco_R_CAD31'}
REF_NAMES={'helmet':'Casco_original_CAD31_ref','mask':'Mascara_original_CAD31_ref'}
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main(project,out):
    if out.exists():raise FileExistsError(out)
    old=project/'generated'/'CAD30';prev=json.loads((old/'manifest.json').read_text(encoding='utf-8'))
    if (prev.get('revision'),prev.get('back_revision'),prev.get('chest_revision'))!=('CAD30','CAD25','CAD22'):raise ValueError('Wrong baseline')
    assets=dict(prev['assets']);master=project/'master';refs=body(master)
    for k,n in prev['left_assets'].items():refs[n]=npz(project/'generated'/('CAD13' if k=='glove' else 'CAD12')/(n+'.npz'),assets[n]['sha256'])
    for n in prev['right_assets'].values():refs[n]=npz(project/'generated'/'CAD14'/(n+'.npz'),assets[n]['sha256'])
    for n,rev in [(prev['chest_asset'],'CAD22'),(prev['back_asset'],'CAD25'),*[(n,'CAD25') for n in [*prev['fin_assets'].values(),*prev['cap_assets'].values()]]]:
        refs[n]=npz(project/'generated'/rev/(n+'.npz'),assets[n]['sha256'])
    for n in [prev['belt_asset'],prev['yellow_asset'],*prev['boot_assets'].values()]:
        refs[n]=npz(old/(n+'.npz'),assets[n]['sha256'])
    models=build(master);originals=load_posed(master,ORIGINALS)
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        folder=Path(tmp);checks={}
        for k,(v,f) in models.items():
            n=NAMES[k];m=trimesh.Trimesh(v,f,process=False)
            if not m.is_watertight or not m.is_winding_consistent or m.volume<=0 or np.any(m.area_faces<=0) or len(m.split(only_watertight=False))!=1:raise ValueError('Invalid head mesh '+k)
            checks[k]=screen(m,{**refs,**{NAMES[l]:data for l,data in models.items() if l!=k}})
            p=folder/(n+'.npz');np.savez_compressed(p,vertices=v,faces=f)
            m.export(folder/(n+'.stl'));exported=trimesh.load(folder/(n+'.stl'),force='mesh')
            if not exported.is_watertight or not exported.is_winding_consistent or len(exported.faces)!=len(f):raise ValueError('Invalid STL roundtrip '+k)
            assets[n]={'sha256':digest(p),'vertices':len(v),'triangles':len(f),'volume_mm3':float(m.volume),'bounds_mm':m.bounds.tolist(),'source':SOURCES[k][1]}
        for k,(v,f) in originals.items():
            n=REF_NAMES[k];p=folder/(n+'.npz');np.savez_compressed(p,vertices=v,faces=f)
            assets[n]={'sha256':digest(p),'vertices':len(v),'triangles':len(f),'reference_only':True}
        # Nominal removal checkpoints; not a certified continuous path.
        v,f=models['mask'];obstacles={**refs,**{NAMES[k]:d for k,d in models.items() if k!='mask'}}
        removal={}
        for dy,dz in [(0.5,.5),(1,1),(2,2),(3,2),(4,2),(8,0),(16,0),(30,0)]:
            moved=trimesh.Trimesh(v+[0,-dy,dz],f,process=False)
            removal[f'{dy},{dz}']=screen(moved,obstacles)
        info={**prev,'revision':'CAD31','head_revision':'CAD31','status':'Original-derived helmet and removable mask visual prototype; magnetic retention pending; no print approval','assets':assets,'head_assets':NAMES,'head_references':REF_NAMES,'head_sampled_overlaps':checks,'head_trim_planes':PLANES,'mask_removal_checkpoints_mm':removal,'head_magnet_status':'Not modeled: measure shell and mask thickness and select retention before drilling; original discs are separate visual references'}
        (folder/'manifest.json').write_text(json.dumps(info,indent=2),encoding='utf-8')
        out.mkdir(exist_ok=False)
        for p in folder.iterdir():shutil.move(str(p),str(out/p.name))
        print(json.dumps(info,indent=2))
if __name__=='__main__':
    project=Path(__file__).resolve().parent.parent
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,default=project/'generated'/'CAD31');main(project,p.parse_args().output)
