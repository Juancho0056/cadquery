#!/usr/bin/env python3
"""CAD26 waist and visual rear lower plate; keep CAD25 torso intact."""
import argparse,hashlib,json,tempfile,shutil
from pathlib import Path
import numpy as np
import cadquery as cq
import trimesh
from build_lower_CAD26 import belt,yellow,belt_colors
from build_torso_CAD25 import grid,SPACING
from cad07_body_reference import body,npz
NAMES={'belt':'Cinturon_CAD26','yellow':'Proteccion_amarilla_CAD26'}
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
 solids={'belt':belt(),'yellow':yellow()}
 pair=solids['belt'].intersect(solids['yellow']).Volume()
 if pair>1e-6:raise ValueError('Belt/yellow interference')
 out.parent.mkdir(parents=True,exist_ok=True)
 with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
  folder=Path(tmp);assets=dict(prev['assets']);screen={};boot_screen={}
  for k,s in solids.items():
   n=NAMES[k];cq.exporters.export(s,str(folder/(n+'.step')));p=folder/(n+'.stl');cq.exporters.export(s,str(p),tolerance=.035,angularTolerance=.1)
   m=trimesh.load(str(p),force='mesh')
   if not m.is_watertight or not m.is_winding_consistent or m.volume<=0:raise ValueError('Invalid STL '+k)
   lo=np.floor((m.bounds[0]-.5)/SPACING)*SPACING;shape=tuple((np.ceil((m.bounds[1]+.5-lo)/SPACING)).astype(int)+1)
   A=grid(m.vertices,m.faces,lo,shape);screen[k]={};boot_screen[k]={}
   for label,(v,f) in {**refs,**originals}.items():
    disjoint=bool(np.any(v.max(0)<m.bounds[0]) or np.any(v.min(0)>m.bounds[1]))
    count=0 if disjoint else int((A&grid(v,f,lo,shape)).sum())
    record={'method':'disjoint bounds' if disjoint else 'grid','overlap_points':count}
    if label in originals:boot_screen[k][label]=record
    else:
     screen[k][label]=record
     if count:raise ValueError('Sampled overlap '+k+'/'+label)
   p=folder/(n+'.npz');data={'vertices':m.vertices,'faces':m.faces}
   if k=='belt':data['materials']=belt_colors(m.vertices,m.faces)
   np.savez_compressed(p,**data);assets[n]={'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'vertices':len(m.vertices),'triangles':len(m.faces),'volume_mm3':s.Volume(),'cad_faces':len(s.Faces())}
  info={**prev,'revision':'CAD26','back_revision':'CAD25','lower_revision':'CAD26','status':'Visual lower armor only; yellow retention unresolved, original boots are references; no print approval','assets':assets,'belt_asset':NAMES['belt'],'yellow_asset':NAMES['yellow'],'yellow_magnet_status':'BLOCKED: existing dorsal geometry overlaps original lower rear magnet axis; no hole cut','lower_pair_intersection_mm3':pair,'lower_sampled_overlaps':screen,'original_boot_screen':boot_screen}
  (folder/'manifest.json').write_text(json.dumps(info,indent=2),encoding='utf-8')
  out.mkdir(exist_ok=False)
  for p in folder.iterdir():shutil.move(str(p),str(out/p.name))
  print(json.dumps(info,indent=2))
if __name__=='__main__':
 project=Path(__file__).resolve().parent.parent
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,default=project/'generated'/'CAD26');main(project,p.parse_args().output)
