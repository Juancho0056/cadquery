#!/usr/bin/env python3
"""CAD29: preserve CAD28 geometry, expand belt paint and build one left boot."""
import argparse,hashlib,json,tempfile,shutil
from pathlib import Path
import numpy as np
import trimesh
import cadquery as cq
from build_lower_CAD29 import boot,belt_colors,boot_colors
from build_lower_assembly_CAD28 import BOOT_HASHES
from build_torso_CAD25 import grid,SPACING
from cad07_body_reference import body,npz

def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main(project,out):
 if out.exists():raise FileExistsError(out)
 old=project/'generated'/'CAD28';prev=json.loads((old/'manifest.json').read_text(encoding='utf-8'))
 if (prev.get('revision'),prev.get('back_revision'),prev.get('chest_revision'))!=('CAD28','CAD25','CAD22'):raise ValueError('Wrong baseline')
 assets=dict(prev['assets']);refs=body(project/'master')
 for k,n in prev['left_assets'].items():refs[n]=npz(project/'generated'/('CAD13' if k=='glove' else 'CAD12')/(n+'.npz'),assets[n]['sha256'])
 for n in prev['right_assets'].values():refs[n]=npz(project/'generated'/'CAD14'/(n+'.npz'),assets[n]['sha256'])
 for n,rev in [(prev['chest_asset'],'CAD22'),(prev['back_asset'],'CAD25'),*[(n,'CAD25') for n in [*prev['fin_assets'].values(),*prev['cap_assets'].values()]]]:
  refs[n]=npz(project/'generated'/rev/(n+'.npz'),assets[n]['sha256'])
 for k in ('belt','yellow'):
  n=prev[k+'_asset'];refs[n]=npz(old/(n+'.npz'),assets[n]['sha256'])
 originals={n:npz(project/'master'/(n+'.npz'),h) for n,h in BOOT_HASHES.items()}
 refs['Bota_R_original']=originals['Bota_R_ensamblaje']
 out.parent.mkdir(parents=True,exist_ok=True)
 with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
  folder=Path(tmp)
  bname='Cinturon_CAD29';yname=prev['yellow_asset'];name='Bota_L_CAD29'
  v,f=refs[prev['belt_asset']];m=trimesh.Trimesh(v,f,process=False)
  labels=belt_colors(v,f)
  with np.load(old/(prev['belt_asset']+'.npz'),allow_pickle=False) as a:prior=a['materials']
  if len(labels)!=len(f) or not np.all(labels[prior==1]==1) or labels.sum()<=prior.sum():raise ValueError('Belt paint regression')
  p=folder/(bname+'.npz');np.savez_compressed(p,vertices=v,faces=f,materials=labels)
  assets[bname]={**assets[prev['belt_asset']],'sha256':digest(p)}
  shutil.copyfile(old/(prev['belt_asset']+'.stl'),folder/(bname+'.stl'))
  for ext in ('.npz','.stl'):shutil.copyfile(old/(yname+ext),folder/(yname+ext))
  if digest(folder/(yname+'.npz'))!=assets[yname]['sha256']:raise ValueError('Yellow changed')
  s=boot();cq.exporters.export(s,str(folder/(name+'.step')))
  cq.exporters.export(s,str(folder/(name+'.stl')),tolerance=.035,angularTolerance=.1)
  b=trimesh.load(folder/(name+'.stl'),force='mesh')
  if not b.is_watertight or not b.is_winding_consistent or b.volume<=0 or len(b.split())!=1:raise ValueError('Invalid boot mesh')
  lo=np.floor((b.bounds[0]-.5)/SPACING)*SPACING;shape=tuple((np.ceil((b.bounds[1]+.5-lo)/SPACING)).astype(int)+1)
  A=grid(b.vertices,b.faces,lo,shape);screen={}
  for label,(neighbor_v,neighbor_f) in refs.items():
   disjoint=bool(np.any(neighbor_v.max(0)<b.bounds[0]) or np.any(neighbor_v.min(0)>b.bounds[1]))
   count=0 if disjoint else int((A&grid(neighbor_v,neighbor_f,lo,shape)).sum())
   screen[label]={'method':'disjoint bounds' if disjoint else 'grid','overlap_points':count}
   if count:raise ValueError('Boot sampled overlap: '+label)
  p=folder/(name+'.npz');bc=boot_colors(b.vertices,b.faces)
  if set(np.unique(bc))!={0,1}:raise ValueError('Missing boot paint zones')
  np.savez_compressed(p,vertices=b.vertices,faces=b.faces,materials=bc)
  assets[name]={'sha256':digest(p),'vertices':len(b.vertices),'triangles':len(b.faces),'volume_mm3':s.Volume(),'cad_faces':len(s.Faces())}
  info={**prev,'revision':'CAD29','lower_revision':'CAD29','boot_revision':'CAD29','status':'Left boot visual prototype; right original reference; retention unresolved; no print approval','assets':assets,'belt_asset':bname,'yellow_asset':yname,'boot_asset':name,'boot_side':'L','boot_sampled_overlaps':screen,'boot_magnet_status':'Not modeled; original foot and retention interfaces unchanged','belt_paint':{'previous_faces':int(prior.sum()),'new_faces':int(labels.sum()),'previous_area_mm2':float(m.area_faces[prior==1].sum()),'new_area_mm2':float(m.area_faces[labels==1].sum())},'boot_paint_area_mm2':float(b.area_faces[bc==1].sum())}
  (folder/'manifest.json').write_text(json.dumps(info,indent=2),encoding='utf-8')
  out.mkdir(exist_ok=False)
  for p in folder.iterdir():shutil.move(str(p),str(out/p.name))
  print(json.dumps(info,indent=2))
if __name__=='__main__':
 project=Path(__file__).resolve().parent.parent
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,default=project/'generated'/'CAD29');main(project,p.parse_args().output)
