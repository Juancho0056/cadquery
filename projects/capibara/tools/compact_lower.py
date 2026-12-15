#!/usr/bin/env python3
"""Conservative lower armor compaction; preserve exact Blender-local float32 coordinates."""
import argparse, hashlib, io, json, zipfile
from pathlib import Path
import numpy as np
SOURCE='518bf062d120dcc9346fc8b3c2c32d5e3305f07a2924cdd7464f375dc94d771c'
IDS={'P05_01','P05_02','P05_03'}
def sha(raw): return hashlib.sha256(raw).hexdigest()
def build(archive,output):
    with archive.open('rb') as f:
        if hashlib.file_digest(f,'sha256').hexdigest()!=SOURCE: raise ValueError('Wrong archive')
    output.mkdir(parents=True,exist_ok=False)
    report={'source_sha256':SOURCE,'status':'static candidate; Blender and fit not tested','parts':[]}
    with zipfile.ZipFile(archive) as z:
        rows=[r for r in json.loads(z.read('R13_06B_Integracion.json'))['parts'] if r['id'] in IDS]
        if len(rows)!=3 or {r['id'] for r in rows}!=IDS:raise ValueError('Wrong part inventory')
        for r in rows:
            raw=z.read(r['file'])
            if sha(raw)!=r['sha256']:raise ValueError('Wrong source hash')
            with np.load(io.BytesIO(raw),allow_pickle=False) as a:v,f=a['vertices'],a['faces']
            if v.shape!=(r['vertices'],3) or f.shape!=(r['faces'],3) or not np.isfinite(v).all() or not np.issubdtype(f.dtype,np.integer) or f.min()<0 or f.max()>=len(v) or f.max()>np.iinfo(np.int32).max:raise ValueError('Invalid source geometry')
            pivot=(v.min(0)+v.max(0))/2
            local=(v-pivot).astype(np.float32);faces=f.astype(np.int32)
            err=float(np.linalg.norm(local.astype(float)+pivot.astype(np.float32).astype(float)-v,axis=1).max())
            if err>1e-5:raise ValueError('Coordinate tolerance')
            if not np.array_equal(f,faces):raise ValueError('Connectivity changed')
            asset=output/(r['id']+'.npz');np.savez_compressed(asset,vertices=local,faces=faces)
            with np.load(asset,allow_pickle=False) as q:
                if not np.array_equal(local,q['vertices']) or not np.array_equal(f,q['faces']):raise ValueError('Round trip failed')
            edges=np.sort(np.concatenate([faces[:,[0,1]],faces[:,[1,2]],faces[:,[2,0]]]),axis=1)
            _,counts=np.unique(edges,axis=0,return_counts=True)
            report['parts'].append({'id':r['id'],'name':r['name'],'source':r['file'],'source_sha256':r['sha256'],'asset':asset.name,'asset_sha256':sha(asset.read_bytes()),'before_bytes':len(raw),'after_bytes':asset.stat().st_size,'vertices':len(v),'faces':len(f),'pivot_mm':pivot.astype(np.float32).tolist(),'max_error_mm':err,'closed_edge_topology':bool(np.all(counts==2)),'boundary_edges':int(np.sum(counts==1)),'nonmanifold_edges':int(np.sum(counts>2)),'exact_local_float32':True,'face_indices_exact':True})
        y=json.loads(z.read('R12C20C_Report.json')); raw=z.read('R12C20C_Amarilla.npz'); orig=z.read('armadura_original/P05_04.npz')
        if sha(raw)!=y['geometry_sha256']:raise ValueError('Yellow hash mismatch')
        with np.load(io.BytesIO(raw),allow_pickle=False) as a,np.load(io.BytesIO(orig),allow_pickle=False) as b:
            if a['vertices'].shape!=b['vertices'].shape or not np.array_equal(a['faces'],b['faces']):raise ValueError('Yellow topology changed')
        report['yellow']={'id':'P05_04','source':'R12C20C_Amarilla.npz','status':'preserve original reversible shape key; distorted cavity, not printable','candidate_bytes':len(raw),'original_bytes':len(orig),'source_sha256':sha(raw),'original_sha256':sha(orig),'topology_matches':True,'magnetic_warning':y['magnetic']['warning']}
    for k in ('before_bytes','after_bytes','vertices','faces'):report[k]=sum(r[k] for r in report['parts'])
    report['max_error_mm']=max(r['max_error_mm'] for r in report['parts'])
    (output/'lower_manifest.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
    return report
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('archive',type=Path);p.add_argument('output',type=Path);a=p.parse_args();print(json.dumps(build(a.archive,a.output),indent=2))
