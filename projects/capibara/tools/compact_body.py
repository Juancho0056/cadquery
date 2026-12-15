#!/usr/bin/env python3
"""Create compact body assets, identical at Blender float32 input precision."""
import argparse, hashlib, json, zipfile
from pathlib import Path
import numpy as np
SOURCE='518bf062d120dcc9346fc8b3c2c32d5e3305f07a2924cdd7464f375dc94d771c'

def sha(b): return hashlib.sha256(b).hexdigest()

def parse(raw):
    v,f=[],[]
    for line in raw.decode().splitlines():
        fields=line.split()
        if not fields: continue
        if fields[0]=='v': v.append(tuple(map(float,fields[1:4])))
        elif fields[0]=='f': f.append(tuple(int(x.split('/')[0])-1 for x in fields[1:]))
    if not v or not f or any(len(t)<3 for t in f): raise ValueError('Invalid polygons')
    a=np.asarray(v,dtype=np.float64);b=np.asarray([i for t in f for i in t],dtype=np.int64); offsets=np.r_[0,np.cumsum([len(t) for t in f],dtype=np.int64)]
    if offsets[-1]>np.iinfo(np.int32).max: raise ValueError('Too many indices')
    if not np.isfinite(a).all() or b.min()<0 or b.max()>=len(a) or b.max()>np.iinfo(np.int32).max: raise ValueError('Invalid mesh')
    return a,b,offsets

def build(archive,output):
    with archive.open('rb') as f:
        if hashlib.file_digest(f,'sha256').hexdigest()!=SOURCE: raise ValueError('Wrong archive')
    output.mkdir(parents=True,exist_ok=False)
    report={'source_sha256':SOURCE,'parts':[],'status':'static candidate; Blender validation pending'}
    with zipfile.ZipFile(archive) as z:
        meta=json.loads(z.read('Body_validation.json')); hashes=json.loads(z.read('inventario.json'))['body_sha256']
        if len(meta['parts'])!=13: raise ValueError('Expected 13 parts')
        for row in meta['parts']:
            name=row['name'];raw=z.read(name+'.obj')
            if sha(raw)!=hashes[name+'.obj']: raise ValueError('Source hash mismatch')
            v,f,offsets=parse(raw)
            if len(v)!=row['vertices'] or len(offsets)-1!=row['polygons']: raise ValueError('Source topology mismatch')
            a=v.astype(np.float32);b=f.astype(np.int32)
            err=float(np.linalg.norm(v-a.astype(float),axis=1).max())
            if err>1e-5 or not np.array_equal(f,b): raise ValueError('Precision or topology limit')
            asset=output/(name+'.npz');np.savez_compressed(asset,vertices=a,indices=b,offsets=offsets.astype(np.int32))
            with np.load(asset,allow_pickle=False) as q:
                if not np.array_equal(q['vertices'],v.astype(np.float32)) or not np.array_equal(q['indices'],f) or not np.array_equal(q['offsets'],offsets): raise ValueError('Round trip mismatch')
            report['parts'].append({'name':name,'asset':asset.name,'source_sha256':sha(raw),'asset_sha256':sha(asset.read_bytes()),'before_bytes':len(raw),'after_bytes':asset.stat().st_size,'vertices':len(v),'faces':len(offsets)-1,'max_error_mm':err,'origin_mm':row['assembly_origin_mm'],'float32_exact':True,'face_indices_exact':True})
    report['before_bytes']=sum(r['before_bytes'] for r in report['parts']);report['after_bytes']=sum(r['after_bytes'] for r in report['parts']);report['vertices']=sum(r['vertices'] for r in report['parts']);report['faces']=sum(r['faces'] for r in report['parts']);report['max_error_mm']=max(r['max_error_mm'] for r in report['parts'])
    (output/'body_manifest.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n',encoding='utf-8')
    print(json.dumps(report,indent=2))
    return report

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('archive',type=Path);p.add_argument('output',type=Path);a=p.parse_args();build(a.archive,a.output)
