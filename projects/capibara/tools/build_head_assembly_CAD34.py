#!/usr/bin/env python3
"""CAD34: refine helmet rear only, preserve other CAD33 files and datums."""
import argparse,hashlib,json,tempfile,shutil
from pathlib import Path
import numpy as np
import trimesh
from cad07_body_reference import body
from cad34_assembly import load,pair,active
from build_head_CAD34 import refine_rear

def main(project,out):
    if out.exists():raise FileExistsError(out)
    prev=json.loads((project/'generated'/'CAD33'/'manifest.json').read_text(encoding='utf-8'))
    if (prev['revision'],prev['head_revision'],prev['platform_revision'])!=('CAD33','CAD32','CAD33'):raise ValueError('Wrong baseline')
    parts=load(project,prev);refs=body(project/'master')
    old=prev['head_assets']['helmet'];v,f=parts[old];w,stats=refine_rear(v,f)
    model=(w,f);name='Casco_CAD34'
    others={**refs,**{n:p for n,p in parts.items() if n not in (old,prev['cover_asset'])}}
    checks={n:pair(model,p) for n,p in others.items()}
    if any(c['overlap_points'] for c in checks.values()):raise ValueError('Helmet collision: '+str({n:c for n,c in checks.items() if c['overlap_points']}))
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        folder=Path(tmp);p=folder/(name+'.npz');np.savez_compressed(p,vertices=w,faces=f)
        m=trimesh.Trimesh(w,f,process=False);m.export(folder/(name+'.stl'))
        t=trimesh.load(folder/(name+'.stl'),force='mesh')
        if not t.is_watertight or not t.is_winding_consistent or len(t.faces)!=len(f):raise ValueError('STL roundtrip')
        assets={**prev['assets'],name:{'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'vertices':len(w),'triangles':len(f),'volume_mm3':float(m.volume),'source':old}}
        info={**prev,'revision':'CAD34','head_revision':'CAD34','head_assets':{**prev['head_assets'],'helmet':name},'assets':assets,'rear_refinement':stats,'rear_helmet_sampled_overlaps':checks,'status':'Rear refinement; magnetic retention of mask, belt and yellow still unresolved; physical approval pending'}
        (folder/'manifest.json').write_text(json.dumps(info,indent=2),encoding='utf-8')
        out.mkdir(exist_ok=False)
        for p in folder.iterdir():shutil.move(str(p),str(out/p.name))
        print(json.dumps(stats,indent=2))
if __name__=='__main__':
    project=Path(__file__).resolve().parent.parent
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,default=project/'generated'/'CAD34');main(project,p.parse_args().output)
