#!/usr/bin/env python3
"""Store exact changed local float32 vertices for reversible R13.08B Shape Keys."""
import argparse, hashlib, io, json, zipfile
from pathlib import Path
import numpy as np
SOURCE='518bf062d120dcc9346fc8b3c2c32d5e3305f07a2924cdd7464f375dc94d771c'
PARTS=[('P01_01','R12C19J4_Casco.npz','R13_08B_Casco_candidato.npz','R12C19J4_Ajuste_lengueta_y_borde','R13_08B_Ajuste_cabeza'),('P01_02','R12C19J3_Mascara.npz','R13_08B_Mascara_candidata.npz','R12C19J3_Ajuste_borde_mascara','R13_08B_Ajuste_casco')]
def sha(raw):return hashlib.sha256(raw).hexdigest()
def array_sha(a):return sha(np.ascontiguousarray(a,dtype='<f4').tobytes())
def build(archive,output):
    with archive.open('rb') as f:
        if hashlib.file_digest(f,'sha256').hexdigest()!=SOURCE:raise ValueError('Wrong archive')
    output.mkdir(parents=True,exist_ok=False)
    report={'source_sha256':SOURCE,'status':'exact local shape-key coordinates; Blender validation pending','parts':[]}
    with zipfile.ZipFile(archive) as z:
        rows={r['id']:r for r in json.loads(z.read('inventario.json'))['components']}
        for ident,prior,target,prior_key,new_key in PARTS:
            r=rows[ident]; center=(np.asarray(r['min_mm'])+np.asarray(r['max_mm']))/2
            def load(name):
                raw=z.read(name)
                with np.load(io.BytesIO(raw),allow_pickle=False) as a:return raw,a['vertices'],a['faces']
            raw,p,f=load(prior);raw2,v,g=load(target);orig,ov,of=load('armadura_original/'+r['file'])
            if sha(orig)!=r['sha256'] or p.shape!=v.shape or p.shape!=ov.shape or not np.array_equal(f,g) or not np.array_equal(f,of) or not np.isfinite(p).all() or not np.isfinite(v).all():raise ValueError('Topology or source mismatch')
            a=(p-center).astype('<f4');b=(v-center).astype('<f4');idx=np.flatnonzero(np.any(a.view('<u4')!=b.view('<u4'),axis=1)).astype('<i4')
            asset=output/(ident+'_R13_08B_key.npz');np.savez_compressed(asset,indices=idx,coordinates=b[idx])
            with np.load(asset,allow_pickle=False) as d:
                recovered=a.copy();recovered[d['indices']]=d['coordinates']
            if recovered.tobytes()!=b.tobytes():raise ValueError('Not bit-exact')
            report['parts'].append(dict(id=ident,prior=prior,target=target,prior_key=prior_key,new_key=new_key,center_mm=center.tolist(),vertices=len(v),faces=len(g),changed_vertices=len(idx),before_bytes=len(raw2),after_bytes=asset.stat().st_size,asset=asset.name,asset_sha256=sha(asset.read_bytes()),prior_local_sha256=array_sha(a),target_local_sha256=array_sha(b),source_target_sha256=sha(raw2),exact=True))
    report['before_bytes']=sum(r['before_bytes'] for r in report['parts']);report['after_bytes']=sum(r['after_bytes'] for r in report['parts'])
    (output/'head_manifest.json').write_text(json.dumps(report,indent=2)+'\n')
    return report
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('archive',type=Path);p.add_argument('output',type=Path);a=p.parse_args();print(json.dumps(build(a.archive,a.output),indent=2))
