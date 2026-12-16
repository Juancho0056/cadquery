#!/usr/bin/env python3
"""Full static assembly audit and arm trial export. Does not certify physical fit."""
import argparse,json
from pathlib import Path
from itertools import combinations
import numpy as np
import trimesh
from cad07_body_reference import body
from cad35_assembly import load,active,pair

def topology(data):
    v,f=data;m=trimesh.Trimesh(v,f,process=False)
    return {'closed':bool(m.is_watertight),'oriented':bool(m.is_winding_consistent),'positive_volume':bool(m.volume>0),'degenerate_faces':int(np.count_nonzero(m.area_faces<=0)),'triangles':len(f),'bounds_mm':m.bounds.tolist()}

def main(project,export):
    folder=project/'generated'/'CAD35';manifest=json.loads((folder/'manifest.json').read_text(encoding='utf-8'))
    if manifest['revision']!='CAD35':raise ValueError('Wrong baseline')
    parts=load(project,manifest);refs=body(project/'master')
    result={'revision':'CAD35','scope':'Static sampled assembly; excludes intentional body-to-body interfaces','topology':{n:topology(d) for n,d in parts.items()},'configurations':{},'physical_approval':False}
    cache={}
    for mode in ('fins','caps'):
        model=active(parts,manifest,mode);hits=[]
        for n,d in model.items():
            for k,e in refs.items():
                key=tuple(sorted((n,k)))
                if key not in cache:cache[key]=pair(d,e)
                if cache[key]['overlap_points']:hits.append({'pair':key,**cache[key]})
        for (n,d),(k,e) in combinations(model.items(),2):
            key=tuple(sorted((n,k)))
            if key not in cache:cache[key]=pair(d,e)
            if cache[key]['overlap_points']:hits.append({'pair':key,**cache[key]})
        result['configurations'][mode]={'active_armor_parts':len(model),'sampled_overlap_pairs':hits,'pair_count':len(model)*len(refs)+len(model)*(len(model)-1)//2}
    result['topology_failures']=[n for n,t in result['topology'].items() if not(t['closed'] and t['oriented'] and t['positive_volume'] and t['degenerate_faces']==0)]
    result['retention_pending']=['mask-to-helmet','helmet-to-body','side discs','belt underside','yellow rear','boot-to-body','platform physical retention']
    result['static_pass']=not result['topology_failures'] and all(not d['sampled_overlap_pairs'] for d in result['configurations'].values())
    p=folder/'assembly_audit.json';p.write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps(result,indent=2))
    if export:
        if export.exists():raise FileExistsError(export)
        names=[*manifest['left_assets'].values(),*manifest['right_assets'].values()]
        if any(n in result['topology_failures'] for n in names):raise ValueError('Invalid arm topology')
        export.mkdir(parents=True)
        for n in names:
            v,f=parts[n];m=trimesh.Trimesh(v,f,process=False)
            color='amarillo' if n.startswith('Union') else 'rojo'
            d=export/color;d.mkdir(exist_ok=True)
            p=d/(n+'.stl');m.export(p)
            check=trimesh.load(p,force='mesh')
            if not check.is_watertight or not check.is_winding_consistent:raise ValueError('Arm STL roundtrip '+n)
        (export/'README.txt').write_text('8 arm trial parts. Assembly coordinates in mm; import separately, arrange and orient in slicer. No geometry edits, no automatic print approval. Check supports, pockets, polarity and fit before bonding. Keep magnets permanently secured and inaccessible to children.\n',encoding='utf-8')
    if not result['static_pass']:raise SystemExit('Static assembly audit found issues; see '+str(folder/'assembly_audit.json'))
if __name__=='__main__':
    project=Path(__file__).resolve().parent.parent
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--export-arm-trials',type=Path);main(project,p.parse_args().export_arm_trials)
