#!/usr/bin/env python3
"""Repair disconnected vertex fans while preserving face order and original vertex IDs."""
import argparse, hashlib, io, json, zipfile
from pathlib import Path
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

SOURCE="518bf062d120dcc9346fc8b3c2c32d5e3305f07a2924cdd7464f375dc94d771c"
PARTS={
 "R13_02D_Pechera.npz":("a2021665b9bf2639012e1a99ed982e4ff08426d1a93af1194c7b2cc12197be1c","d6acf6ae69d4fa6f87807f3a0e295e29dc251ea1955f44a710e843e16d006e8a","6bb4b6b469cbf046521256d831cffee899a2979fca785dfd77af49b5021c3c47"),
 "R12C20C_Amarilla.npz":("d369c47509555c3c0ddef4113306d8365b71cd4c3b5393058ba00b9788f0145c","35e5780af52fc898d4ae5af8306ae0230963c7e361f827ed59cd107c72a20cd6","427ea83a1d13784cd585c6d92aa92ea64aa66c72447954118c560e85462640e8")
}
def sha(b):return hashlib.sha256(b).hexdigest()

def repair(v,f):
    n=len(f); c=np.arange(3*n).reshape(n,3); u=f.ravel(); w=f[:,[1,2,0]].ravel(); a=c.ravel(); b=c[:,[1,2,0]].ravel(); lo=np.minimum(u,w);hi=np.maximum(u,w);order=np.lexsort((hi,lo)); keys=np.c_[lo[order],hi[order]]
    if len(order)%2 or not np.array_equal(keys[::2],keys[1::2]) or np.any(np.all(keys[1:-1:2]==keys[2::2],axis=1)):raise ValueError('nonmanifold edges')
    if np.any(u[order[::2]]==u[order[1::2]]):raise ValueError('inconsistent winding')
    low=np.where(u<w,a,b)[order];high=np.where(u<w,b,a)[order];x=np.r_[low[::2],high[::2]];y=np.r_[low[1::2],high[1::2]]
    k,labels=connected_components(coo_matrix((np.ones(len(x),dtype=np.uint8),(x,y)),shape=(3*n,3*n)).tocsr(),directed=False)
    first=np.full(k,3*n,dtype=np.int64);np.minimum.at(first,labels,np.arange(3*n));source=f.ravel()[first];counts=np.bincount(source,minlength=len(v))
    if np.any(counts==0) or not np.array_equal(source[labels],f.ravel()):raise ValueError('invalid fan mapping')
    first_fan=np.full(len(v),k,dtype=np.int64);np.minimum.at(first_fan,source,np.arange(k)); extra=np.flatnonzero(np.arange(k)!=first_fan[source]);idx=source.copy();idx[extra]=np.arange(len(v),len(v)+len(extra)); vv=np.concatenate([v,v[source[extra]]]);ff=idx[labels].reshape(-1,3).astype(np.int32);mapping=np.r_[np.arange(len(v)),source[extra]].astype(np.int32)
    if not np.array_equal(vv[ff],v[f]) or not np.array_equal(vv[:len(v)],v):raise ValueError('coordinates changed')
    edges=len(order)//2;fg=order.reshape(-1,2)//3; shells,_=connected_components(coo_matrix((np.ones(len(fg)),(fg[:,0],fg[:,1])),shape=(n,n)).tocsr(),directed=False)
    return vv,ff,mapping,{'vertices':len(v),'faces':n,'edges':edges,'euler':len(v)-edges+n,'shells':shells,'singular_vertices':int((counts>1).sum()),'added_vertices':len(extra)}

def build(archive,output):
    with archive.open('rb') as f:
        if hashlib.file_digest(f,'sha256').hexdigest()!=SOURCE:raise ValueError('Wrong archive')
    output.mkdir(parents=True,exist_ok=False)
    report={'status':'topology candidate only; physical and geometric validation pending','parts':[]}
    with zipfile.ZipFile(archive) as z:
        for name,(expected,vhash,fhash) in PARTS.items():
            raw=z.read(name)
            if sha(raw)!=expected:raise ValueError('Source hash mismatch')
            with np.load(io.BytesIO(raw),allow_pickle=False) as a:v,f=a['vertices'],a['faces']
            if v.ndim!=2 or v.shape[1]!=3 or f.ndim!=2 or f.shape[1]!=3 or not np.isfinite(v).all() or f.min()<0 or f.max()>=len(v):raise ValueError('Invalid source mesh')
            w,g,m,before=repair(v,f);_,_,_,after=repair(w,g)
            if after['singular_vertices'] or after['shells']!=1 or after['euler']!=2 or sha(w.tobytes())!=vhash or sha(g.astype('<i4').tobytes())!=fhash:raise ValueError('Unexpected repair')
            path=output/name;np.savez_compressed(path,vertices=w,faces=g)
            with np.load(path,allow_pickle=False) as a:
                if not np.array_equal(a['vertices'][a['faces']],v[f]):raise ValueError('Round trip changed coordinates')
            row={'file':name,'before':before,'after':after,'triangle_coordinates_exact':True,'source_sha256':expected,'candidate_sha256':sha(path.read_bytes()),'coincident_positions':len(w)-len(np.unique(w,axis=0))}
            if name.startswith('R13_02D'):
                groups={}
                with np.load(io.BytesIO(z.read('R13_02D_Grupos.npz')),allow_pickle=False) as a:
                    for key in a.files:groups[key]=np.flatnonzero(np.isin(m,a[key])).astype(a[key].dtype)
                for key in groups:
                    if np.any(groups[key]>=len(v)):raise ValueError('Unexpected split in protected group')
                # Face and corner order preserved; original normals and groups are byte-identical.
                for filename in ('R13_02D_Grupos.npz','R13_02D_Normales.npz'):
                    (output/filename).write_bytes(z.read(filename))
                row['protected_group_membership_unchanged']=True
            report['parts'].append(row)
    (output/'topology_report.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    return report

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('archive',type=Path);p.add_argument('output',type=Path);a=p.parse_args();print(json.dumps(build(a.archive,a.output),indent=2))
