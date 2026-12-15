#!/usr/bin/env python3
"""Build a smaller R13.04S candidate without decimating or changing protected sources."""
import argparse
import hashlib
import io
import json
import re
import zipfile
from pathlib import Path, PurePosixPath
import numpy as np

SOURCE_SHA = '518bf062d120dcc9346fc8b3c2c32d5e3305f07a2924cdd7464f375dc94d771c'
ENTRY = 'setup_R13_04S.py'
# Dynamic filename families used by setup_R13_04P/R and install_R13_04F.
DYNAMIC = r'R13_04(?:J2|J|P|R)_(?:Hombrera|Union|Antebrazo|Mano)_[LR]\.npz'
# Only absolute assembly-coordinate replacements; retain upstream M shape keys and hashed reference geometry.
CAST = r'R13_04(?:R_(?:Hombrera|Antebrazo)_[LR]|S_Antebrazo_R)\.npz'
MAX_ERROR_MM = 0.00001

def digest(data):
    return hashlib.sha256(data).hexdigest()

def compact_mesh(raw):
    with np.load(io.BytesIO(raw), allow_pickle=False) as a:
        if set(a.files) != {'vertices', 'faces'}:
            raise ValueError('Unexpected NPZ schema')
        v, f = a['vertices'], a['faces']
    if v.ndim != 2 or v.shape[1] != 3 or f.ndim != 2 or f.shape[1] != 3:
        raise ValueError('Expected triangulated mesh')
    if not np.isfinite(v).all() or not np.issubdtype(f.dtype, np.integer) or f.min() < 0 or f.max() >= len(v) or f.max() > np.iinfo(np.int32).max:
        raise ValueError('Invalid mesh coordinates or indices')
    w, g = v.astype(np.float32), f.astype(np.int32)
    delta = np.linalg.norm(v.astype(np.float64)-w.astype(np.float64), axis=1)
    err = float(delta.max())
    if err > MAX_ERROR_MM or not np.array_equal(f, g):
        raise ValueError('Precision limit or connectivity violated')
    old = v.astype(np.float64)[f]
    new = w.astype(np.float64)[g]
    a = np.cross(old[:,1]-old[:,0], old[:,2]-old[:,0])
    b = np.cross(new[:,1]-new[:,0], new[:,2]-new[:,0])
    live = np.linalg.norm(a, axis=1) > 0
    if np.any(np.einsum('ij,ij->i', a[live], b[live]) <= 0):
        raise ValueError('Face collapsed or reversed')
    # Signed volume comparison, with unchanged oriented face connectivity.
    va = float(np.einsum('ij,ij->i', old[:,0], np.cross(old[:,1],old[:,2])).sum()/6)
    vb = float(np.einsum('ij,ij->i', new[:,0], np.cross(new[:,1],new[:,2])).sum()/6)
    if abs(vb-va) > max(abs(va)*1e-5, 1e-5):
        raise ValueError('Volume tolerance violated')
    out = io.BytesIO()
    np.savez_compressed(out, vertices=w, faces=g)
    data = out.getvalue()
    with np.load(io.BytesIO(data),allow_pickle=False) as check:
        if not np.array_equal(check['vertices'],w) or not np.array_equal(check['faces'],f):
            raise ValueError('Round trip failed')
    return data, {'vertices':len(v),'faces':len(f),'max_vertex_error_mm':err,'volume_delta_mm3':vb-va}

def select(names, read):
    # Preserve the original armor inventory and all body OBJ sources because the
    # master verifies their hashes and reads some names dynamically from JSON.
    keep = {ENTRY} | {n for n in names if n.startswith('armadura_original/') or n.endswith(('.obj','.mtl')) or re.fullmatch(DYNAMIC,n)}
    scanned = set()
    while pending := {n for n in keep-scanned if n.endswith(('.py','.json'))}:
        for n in pending:
            scanned.add(n)
            text = read(n).decode('utf-8')
            keep |= {x for x in names if x in text or PurePosixPath(x).name in text}
    return keep

def build(source, output):
    with source.open('rb') as f:
        if hashlib.file_digest(f,'sha256').hexdigest() != SOURCE_SHA:
            raise ValueError('Wrong R13.04S source ZIP')
    if source.resolve() == output.resolve() or output.exists():
        raise ValueError('Choose a new output archive')
    with zipfile.ZipFile(source) as z:
        if z.testzip() is not None:
            raise ValueError('ZIP CRC failed')
        names = {i.filename for i in z.infolist() if not i.is_dir()}
        if len(names)!=460:
            raise ValueError('Unexpected source inventory')
        keep = select(names,z.read)
        # Do not change any content whose original hash is recorded in text, even if historical.
        text = b'\n'.join(z.read(n) for n in names if n.endswith(('.py','.json','.md')))
        records = {}
        report = {'status':'CANDIDATE_STATIC_ONLY','original_files':len(names),'original_bytes':sum(z.getinfo(n).file_size for n in names),'retained_files':len(keep),'excluded':sorted(names-keep),'converted':{},'skipped':{}}
        with zipfile.ZipFile(output,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as dest:
            for n in sorted(keep):
                raw = z.read(n); data = raw
                if re.fullmatch(CAST,n) and digest(raw).encode() not in text:
                    try:
                        candidate, metrics = compact_mesh(raw)
                        if len(candidate)<len(raw):
                            data=candidate
                            report['converted'][n] = {**metrics,'before_bytes':len(raw),'after_bytes':len(data),'original_sha256':digest(raw)}
                    except ValueError as exc:
                        report['skipped'][n]=str(exc)
                records[n]={'bytes':len(data),'sha256':digest(data)}
                dest.writestr(n,data)
            report['retained_bytes']=sum(r['bytes'] for r in records.values())
            report['files']=records
            dest.writestr('COMPACT_MANIFEST.json',json.dumps(report,indent=2,sort_keys=True))
    with zipfile.ZipFile(output) as z:
        if z.testzip() is not None or set(z.namelist()) != keep|{'COMPACT_MANIFEST.json'}:
            raise ValueError('Output ZIP verification failed')
        for name,r in records.items():
            if digest(z.read(name))!=r['sha256']:
                raise ValueError('Output hash verification failed: '+name)
    return report

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('source',type=Path)
    p.add_argument('output',type=Path)
    a=p.parse_args()
    report=build(a.source,a.output)
    print(json.dumps({k:v for k,v in report.items() if k not in ('files','excluded')},indent=2))
