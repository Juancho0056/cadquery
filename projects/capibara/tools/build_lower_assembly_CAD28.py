#!/usr/bin/env python3
"""CAD28: constrained exterior smoothing and lower magnet audit; preserve CAD27 fit."""
import argparse,hashlib,json,tempfile,shutil
from pathlib import Path
import numpy as np
import trimesh
from build_lower_CAD27 import LIFT,YELLOW_Z_SCALE
from build_lower_CAD28 import smooth_belt,colors
from cad28_magnet_audit import audit_lower
from build_torso_CAD25 import grid,SPACING
from cad07_body_reference import body,npz
NAMES={'belt':'Cinturon_CAD28','yellow':'Proteccion_amarilla_CAD28'}
BOOT_HASHES={'Bota_L_ensamblaje':'4baf270ffbbed4f1629b0ac07983fb9e0f3f0bd6e886f609b4638957686824fa','Bota_R_ensamblaje':'be3cde2c9fbfd9f995edb6e3f538b31edef08eb80241349e86b8f31a884a18bc'}
def main(project,out):
 if out.exists():raise FileExistsError(out)
 prior=project/'generated'/'CAD25';prev=json.loads((prior/'manifest.json').read_text(encoding='utf-8'))
 if prev.get('revision')!='CAD25' or prev.get('chest_revision')!='CAD22':raise ValueError('Wrong torso reference')
 refs=body(project/'master')
 for k,n in prev['left_assets'].items():refs[n]=npz(project/'generated'/('CAD13' if k=='glove' else 'CAD12')/(n+'.npz'),prev['assets'][n]['sha256'])
 for n in prev['right_assets'].values():refs[n]=npz(project/'generated'/'CAD14'/(n+'.npz'),prev['assets'][n]['sha256'])
 n=prev['chest_asset'];refs[n]=npz(project/'generated'/'CAD22'/(n+'.npz'),prev['assets'][n]['sha256'])
 for n in [prev['back_asset'],*prev['fin_assets'].values(),*prev['cap_assets'].values()]:refs[n]=npz(prior/(n+'.npz'),prev['assets'][n]['sha256'])
 originals={n:npz(project/'master'/(n+'.npz'),h) for n,h in BOOT_HASHES.items()}
 olddir=project/'generated'/'CAD27'
 source=json.loads((olddir/'manifest.json').read_text(encoding='utf-8'))
 if source.get('revision')!='CAD27' or source.get('back_revision')!='CAD25':raise ValueError('Wrong CAD27 baseline')
 base={k:npz(olddir/(source[k+'_asset']+'.npz'),source['assets'][source[k+'_asset']]['sha256']) for k in ('belt','yellow')}
 models={'belt':(smooth_belt(*base['belt']),base['belt'][1]),'yellow':base['yellow']}
 magnetic=audit_lower(refs['Body_lower'],models['belt'],models['yellow'],refs[prev['back_asset']])
 out.parent.mkdir(parents=True,exist_ok=True)
 with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
  folder=Path(tmp);assets=dict(prev['assets']);screen={};boot_screen={};refinement={}
  for k,(v,f) in models.items():
   n=NAMES[k];m=trimesh.Trimesh(v,f,process=False);old=trimesh.Trimesh(*base[k],process=False)
   if len(m.split(only_watertight=False))!=1 or np.any(m.area_faces<1e-10) or np.any(np.sum(m.face_normals*old.face_normals,axis=1)<=0):raise ValueError('Invalid topology '+k)
   if k=='belt' and not np.array_equal(v[base[k][0][:,2]<=18],base[k][0][base[k][0][:,2]<=18]):raise ValueError('Lower bridge changed')
   m.export(folder/(n+'.stl'))
   exported=trimesh.load(folder/(n+'.stl'),force='mesh')
   if not exported.is_watertight or not exported.is_winding_consistent:raise ValueError('Invalid exported STL '+k)
   if not m.is_watertight or not m.is_winding_consistent or m.volume<=0:raise ValueError('Invalid STL '+k)
   lo=np.floor((m.bounds[0]-.5)/SPACING)*SPACING;shape=tuple((np.ceil((m.bounds[1]+.5-lo)/SPACING)).astype(int)+1)
   A=grid(m.vertices,m.faces,lo,shape);screen[k]={};boot_screen[k]={}
   for label,(neighbor_v,neighbor_f) in {**refs,**originals,**{NAMES[l]:data for l,data in models.items() if l!=k}}.items():
    disjoint=bool(np.any(neighbor_v.max(0)<m.bounds[0]) or np.any(neighbor_v.min(0)>m.bounds[1]))
    count=0 if disjoint else int((A&grid(neighbor_v,neighbor_f,lo,shape)).sum())
    record={'method':'disjoint bounds' if disjoint else 'grid','overlap_points':count}
    if label in originals:
     boot_screen[k][label]=record
     if count:raise ValueError('Original boot overlap '+k+'/'+label)
    else:
     screen[k][label]=record
     if count:raise ValueError('Sampled overlap '+k+'/'+label)
   p=folder/(n+'.npz');data={'vertices':m.vertices,'faces':m.faces}
   if k=='belt':data['materials']=colors(m.vertices,m.faces)
   baseline_v=base[k][0]
   if m.vertices.shape!=baseline_v.shape:raise ValueError('Unexpected vertex shape '+k)
   delta=np.linalg.norm(m.vertices-baseline_v,axis=1)
   if delta.max()>.10000001 or (k=='yellow' and np.any(delta)):raise ValueError('Unexpected displacement')
   refinement[k]={'changed_vertices':int(np.count_nonzero(delta)),'max_displacement_mm':float(delta.max()),'gold_faces':int(np.count_nonzero(data.get('materials',[])))}
   np.savez_compressed(p,**data);assets[n]={'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'vertices':len(m.vertices),'triangles':len(m.faces),'volume_mm3':m.volume}
  info={**prev,'revision':'CAD28','back_revision':'CAD25','lower_revision':'CAD28','status':'CAD28 visual finish, magnetic interfaces blocked; no print approval','assets':assets,'belt_asset':NAMES['belt'],'yellow_asset':NAMES['yellow'],'yellow_magnet_status':'Original distorted cavity retained; no functional magnet approval','rear_lift_mm':LIFT,'yellow_height_scale':YELLOW_Z_SCALE,'lower_magnet_audit':magnetic,'lower_refinement':refinement,'lower_sampled_overlaps':screen,'original_boot_screen':boot_screen}
  (folder/'manifest.json').write_text(json.dumps(info,indent=2),encoding='utf-8')
  out.mkdir(exist_ok=False)
  for p in folder.iterdir():shutil.move(str(p),str(out/p.name))
  print(json.dumps(info,indent=2))
if __name__=='__main__':
 project=Path(__file__).resolve().parent.parent
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,default=project/'generated'/'CAD28');main(project,p.parse_args().output)
