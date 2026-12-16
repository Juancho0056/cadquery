#!/usr/bin/env python3
"""CAD32: preserve CAD31 datums; refine shell/mask and rebuild discs."""
import argparse,hashlib,json,tempfile,shutil
from pathlib import Path
import numpy as np
import trimesh
import cadquery as cq
from cad07_body_reference import body,npz
from build_lower_assembly_CAD30 import screen
from build_head_CAD31 import PLANES
from build_head_CAD32 import disc,refine,mask_colors
from cad32_magnet_audit import audit
NAMES={'helmet':'Casco_CAD32','mask':'Mascara_CAD32','discL':'Disco_L_CAD32','discR':'Disco_R_CAD32'}
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main(project,out):
    if out.exists():raise FileExistsError(out)
    old=project/'generated'/'CAD31';prev=json.loads((old/'manifest.json').read_text(encoding='utf-8'));lower=project/'generated'/'CAD30'
    if (prev.get('revision'),prev.get('back_revision'),prev.get('chest_revision'))!=('CAD31','CAD25','CAD22'):raise ValueError('Wrong baseline')
    assets=dict(prev['assets']);master=project/'master';refs=body(master)
    for k,n in prev['left_assets'].items():refs[n]=npz(project/'generated'/('CAD13' if k=='glove' else 'CAD12')/(n+'.npz'),assets[n]['sha256'])
    for n in prev['right_assets'].values():refs[n]=npz(project/'generated'/'CAD14'/(n+'.npz'),assets[n]['sha256'])
    for n,rev in [(prev['chest_asset'],'CAD22'),(prev['back_asset'],'CAD25'),*[(n,'CAD25') for n in [*prev['fin_assets'].values(),*prev['cap_assets'].values()]]]:
        refs[n]=npz(project/'generated'/rev/(n+'.npz'),assets[n]['sha256'])
    for n in [prev['belt_asset'],prev['yellow_asset'],*prev['boot_assets'].values()]:
        refs[n]=npz(lower/(n+'.npz'),assets[n]['sha256'])
    base={k:npz(old/(n+'.npz'),assets[n]['sha256']) for k,n in prev['head_assets'].items()}
    models={k:(refine(*base[k],k),base[k][1]) for k in ('helmet','mask')}
    REF_NAMES=prev['head_references']
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        folder=Path(tmp);checks={};changes={}
        for k,s in [('discL',-1),('discR',1)]:
            v=base[k][0];center=(v[:,1:].min(0)+v[:,1:].max(0))/2
            solid=disc(s,center);n=NAMES[k]
            cq.exporters.export(solid,str(folder/(n+'.step')))
            cq.exporters.export(solid,str(folder/(n+'.stl')),tolerance=.02,angularTolerance=.08)
            m=trimesh.load(folder/(n+'.stl'),force='mesh');models[k]=(m.vertices,m.faces)
        magnetic=audit(models)
        for k,(v,f) in models.items():
            n=NAMES[k];m=trimesh.Trimesh(v,f,process=False)
            if not m.is_watertight or not m.is_winding_consistent or m.volume<=0 or np.any(m.area_faces<=0) or len(m.split(only_watertight=False))!=1:raise ValueError('Invalid head mesh '+k)
            checks[k]=screen(m,{**refs,**{NAMES[l]:data for l,data in models.items() if l!=k}})
            p=folder/(n+'.npz');data={'vertices':v,'faces':f}
            if k in ('helmet','mask'):
                d=np.linalg.norm(v-base[k][0],axis=1)
                if d.max()>.08000001 or not np.array_equal(f,base[k][1]):raise ValueError('Unexpected refinement '+k)
                changes[k]={'changed_vertices':int((d>0).sum()),'max_displacement_mm':float(d.max())}
            if k=='mask':
                labels=mask_colors(v,f)
                if set(np.unique(labels))!={0,1} or not all(np.any((m.triangles_center[:,0]*s>0)&(labels==1)) for s in (-1,1)):raise ValueError('Missing eye paint')
                data['materials']=labels;changes[k]['white_area_mm2']=float(m.area_faces[labels==1].sum())
            np.savez_compressed(p,**data)
            m.export(folder/(n+'.stl'));exported=trimesh.load(folder/(n+'.stl'),force='mesh')
            if not exported.is_watertight or not exported.is_winding_consistent or len(exported.faces)!=len(f):raise ValueError('Invalid STL roundtrip '+k)
            assets[n]={'sha256':digest(p),'vertices':len(v),'triangles':len(f),'volume_mm3':float(m.volume),'bounds_mm':m.bounds.tolist(),'source':prev['head_assets'][k]}
        for n in REF_NAMES.values():
            p=folder/(n+'.npz');shutil.copyfile(old/(n+'.npz'),p)
            if digest(p)!=assets[n]['sha256']:raise ValueError('Reference changed '+n)
        # Nominal removal checkpoints; not a certified continuous path.
        v,f=models['mask'];obstacles={**refs,**{NAMES[k]:d for k,d in models.items() if k!='mask'}}
        removal={}
        for dy,dz in [(0.5,.5),(1,1),(2,2),(3,2),(4,2),(8,0),(16,0),(30,0)]:
            moved=trimesh.Trimesh(v+[0,-dy,dz],f,process=False)
            removal[f'{dy},{dz}']=screen(moved,obstacles)
        info={**prev,'revision':'CAD32','head_revision':'CAD32','status':'Refined head and analytic discs; magnetic retention pending; no print approval','assets':assets,'head_assets':NAMES,'head_references':REF_NAMES,'head_sampled_overlaps':checks,'head_trim_planes':PLANES,'mask_removal_checkpoints_mm':removal,'head_refinement':changes,'head_magnet_audit':magnetic,'head_magnet_status':'No seats cut; center-ray diagnostic only, reinforcement required'}
        (folder/'manifest.json').write_text(json.dumps(info,indent=2),encoding='utf-8')
        out.mkdir(exist_ok=False)
        for p in folder.iterdir():shutil.move(str(p),str(out/p.name))
        print(json.dumps(info,indent=2))
if __name__=='__main__':
    project=Path(__file__).resolve().parent.parent
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,default=project/'generated'/'CAD32');main(project,p.parse_args().output)
