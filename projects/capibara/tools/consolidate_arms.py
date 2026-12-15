#!/usr/bin/env python3
"""Consolidate active R13.04S arm geometry without running historical Blender scripts."""
import argparse, hashlib, io, json, zipfile
from pathlib import Path
import numpy as np
SOURCE = '518bf062d120dcc9346fc8b3c2c32d5e3305f07a2924cdd7464f375dc94d771c'

def build(archive, output):
    with archive.open('rb') as f:
        if hashlib.file_digest(f,'sha256').hexdigest()!=SOURCE: raise ValueError('Unexpected source ZIP')
    output.mkdir(parents=True,exist_ok=False)
    report={'revision':'R13.04S','status':'static arm candidate; no Blender or physical validation','source_sha256':SOURCE,'parts':[]}
    with zipfile.ZipFile(archive) as z:
        def load(n):
            with np.load(io.BytesIO(z.read(n)),allow_pickle=False) as a: return a['vertices'],a['faces']
        p={r['side']:r for r in json.loads(z.read('R13_04P_Informe.json'))}
        m={(r['role'],r['side']):r for r in json.loads(z.read('R13_04M_Informe_superficies.json'))}
        lv,lf=load('R13_04R_Antebrazo_L.npz');rv,rf=load('R13_04S_Antebrazo_R.npz')
        assert np.array_equal(lv*[-1,1,1],rv) and np.array_equal(lf[:,[0,2,1]],rf)
        report['mirror_exact']=True
        originals=set()
        for side,sign,ids in [('L',-1,[2,5,4,7]),('R',1,[1,6,3,8])]:
            for role,ident in zip(['Hombrera','Union','Antebrazo','Mano'],ids):
                row=m[role,side]; source=row['source']; original,_=load(source)
                pivot=np.asarray(p[side]['internal_mouth'] if role=='Hombrera' else (original.astype(float).min(0)+original.astype(float).max(0))/2,dtype=np.float32).astype(float)
                if role=='Hombrera': name=f'R13_04R_Hombrera_{side}.npz'
                elif role=='Antebrazo': name=f'R13_04{"R" if side=="L" else "S"}_Antebrazo_{side}.npz'
                else: name=row['file']
                v,f=load(name); originals.add(name)
                # For M-only pieces replicate the float32 local Basis + delta Shape Key.
                if role in ('Union','Mano'):
                    ov,of=load(source)
                    assert np.array_equal(of,f)
                    exact_center=(ov.astype(float).min(0)+ov.astype(float).max(0))/2
                    local=((ov.astype(float)-exact_center).astype(np.float32).astype(float)+(v-ov)).astype(np.float32)
                    ref=local.astype(float)+pivot
                else:
                    local=(v-pivot).astype(np.float32);ref=v.astype(float)
                if f.min()<0 or f.max()>=len(v) or f.max()>np.iinfo(np.int32).max:raise ValueError('Invalid faces')
                f=f.astype(np.int32); world=local.astype(float)+pivot
                # Store left forearm in assembly coordinates and reflect for the right.
                if role=='Antebrazo':
                    stored=lv.astype(np.float32);stored_f=lf.astype(np.int32); asset='Antebrazo_shared.npz'
                    reconstructed=stored.astype(float)*[sign*-1,1,1]
                    reconstructed=(reconstructed-pivot).astype(np.float32).astype(float)+pivot
                    error=float(np.linalg.norm(reconstructed-ref,axis=1).max())
                else:
                    stored=local;stored_f=f;asset=f'{role}_{side}.npz';error=float(np.linalg.norm(world-ref,axis=1).max())
                if error>1e-5:raise ValueError(f'Coordinate tolerance failed: {role} {side}: {error}')
                file=output/asset
                if not file.exists():np.savez_compressed(file,vertices=stored,faces=stored_f)
                with np.load(file,allow_pickle=False) as a:
                    assert np.array_equal(a['vertices'],stored) and np.array_equal(a['faces'],stored_f)
                edges=np.sort(np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),axis=1)
                _,counts=np.unique(edges,axis=0,return_counts=True)
                if not np.all(counts==2):raise ValueError('Non-closed edge topology')
                report['parts'].append({'role':role,'side':side,'id_original':f'P06_{ident:02d}','asset':asset,'source':name,'source_bytes':z.getinfo(name).file_size,'pivot_mm':pivot.tolist(),'space':'assembly_reflected' if role=='Antebrazo' else 'local','reflect_x':role=='Antebrazo' and side=='R','vertices':len(v),'faces':len(f),'max_coordinate_error_mm':error,'closed_edge_topology':True,'magnetic_reference':p[side] if role=='Hombrera' else None})
        report['original_active_npz_bytes']=sum(z.getinfo(n).file_size for n in originals)
    report['asset_bytes']=sum(p.stat().st_size for p in output.glob('*.npz'))
    report['asset_count']=len(list(output.glob('*.npz')))
    report['assets']={p.name:{'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in sorted(output.glob('*.npz'))}
    (output/'arm_manifest.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n',encoding='utf-8')
    print(json.dumps({k:v for k,v in report.items() if k not in ('parts','assets')},indent=2))
    return report

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('archive',type=Path);p.add_argument('output',type=Path);a=p.parse_args();build(a.archive,a.output)
