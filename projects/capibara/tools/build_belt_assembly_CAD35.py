#!/usr/bin/env python3
"""CAD35: reinforce both belt magnet zones outward, preserve all remaining CAD34 geometry."""
import argparse,hashlib,json,tempfile,shutil
from pathlib import Path
import numpy as np
import trimesh
from cad07_body_reference import body,npz
from cad34_assembly import load,pair
from build_lower_CAD27 import BELT_HASH
from build_belt_CAD35 import reinforce
from cad35_mask_audit import audit

def main(project,out):
    if out.exists():raise FileExistsError(out)
    prev=json.loads((project/'generated'/'CAD34'/'manifest.json').read_text(encoding='utf-8'))
    if (prev['revision'],prev['head_revision'],prev['platform_revision'])!=('CAD34','CAD34','CAD33'):raise ValueError('Wrong baseline')
    parts=load(project,prev);refs=body(project/'master')
    old=prev['belt_asset'];v,f=parts[old];sv,sf=npz(project/'master'/'Correa_ensamblaje.npz',BELT_HASH)
    w,stats=reinforce(v,f,sv,sf);name='Cinturon_CAD35'
    model=(w,f);others={**refs,**{n:p for n,p in parts.items() if n not in (old,prev['cover_asset'])}}
    checks={n:pair(model,p) for n,p in others.items()}
    if any(c['overlap_points'] for c in checks.values()):raise ValueError('Reinforced belt collision: '+str({n:c for n,c in checks.items() if c['overlap_points']}))
    with np.load(project/'generated'/'CAD30'/(old+'.npz'),allow_pickle=False) as source:labels=source['materials']
    if len(labels)!=len(f) or not np.isin(labels,[0,1]).all():raise ValueError('Invalid belt paint')
    head=prev['head_assets'];mask_audit=audit(parts[head['helmet']],parts[head['mask']],refs['Body_upper'])
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        folder=Path(tmp);p=folder/(name+'.npz');np.savez_compressed(p,vertices=w,faces=f,materials=labels)
        m=trimesh.Trimesh(w,f,process=False);m.export(folder/(name+'.stl'))
        t=trimesh.load(folder/(name+'.stl'),force='mesh')
        if not t.is_watertight or not t.is_winding_consistent or len(t.faces)!=len(f):raise ValueError('STL roundtrip')
        assets={**prev['assets'],name:{'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'vertices':len(w),'triangles':len(f),'volume_mm3':float(m.volume),'source':old}}
        info={**prev,'revision':'CAD35','belt_revision':'CAD35','belt_asset':name,'assets':assets,'belt_reinforcement':stats,'belt_sampled_overlaps':checks,'mask_oblique_audit':mask_audit,'belt_magnet_status':'Both bridge zones thickened; pockets NOT cut; physical retention pending','status':'Visual reinforced belt candidate; mask, yellow and final retention unresolved; no print approval'}
        (folder/'manifest.json').write_text(json.dumps(info,indent=2),encoding='utf-8')
        out.mkdir(exist_ok=False)
        for p in folder.iterdir():shutil.move(str(p),str(out/p.name))
        print(json.dumps({'belt':stats,'mask':mask_audit},indent=2))
if __name__=='__main__':
    project=Path(__file__).resolve().parent.parent
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,default=project/'generated'/'CAD35');main(project,p.parse_args().output)
