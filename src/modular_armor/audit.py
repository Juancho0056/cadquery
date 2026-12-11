"""Read-only audit of local 3MF component meshes. No fabrication certification."""
import argparse, hashlib, json, zipfile
from pathlib import Path
import numpy as np
import trimesh as tm
from lxml import etree as E
Q=lambda n:'{http://schemas.microsoft.com/3dmanufacturing/core/2015/02}'+n
MODEL='3D/Objects/object_1.model'

def read_plate(path):
    with zipfile.ZipFile(path) as z:
        if z.testzip() is not None: raise ValueError('Invalid ZIP')
        root=E.fromstring(z.read(MODEL))
    out={}
    for ob in root.find(Q('resources')).findall(Q('object')):
        mesh=ob.find(Q('mesh'))
        if mesh is None: raise ValueError('Expected flat local meshes')
        v=np.array([[float(a.get(k)) for k in 'xyz'] for a in mesh.find(Q('vertices'))])
        f=np.array([[int(a.get(k)) for k in ('v1','v2','v3')] for a in mesh.find(Q('triangles'))])
        oid=int(ob.get('id'))
        if oid in out or not np.isfinite(v).all() or f.min()<0 or f.max()>=len(v):raise ValueError('Invalid mesh')
        out[oid]=tm.Trimesh(v,f,process=False)
    return out

def audit(reference,revision):
    a,b=read_plate(reference),read_plate(revision)
    if a.keys()!=b.keys():raise ValueError('Object IDs differ')
    rows=[]
    for oid in sorted(a):
        x,y=a[oid],b[oid];same=np.array_equal(x.faces,y.faces) and np.array_equal(x.vertices,y.vertices)
        dims=y.extents-x.extents
        rows.append(dict(id=oid,reference_extent_mm=x.extents.tolist(),revision_extent_mm=y.extents.tolist(),extent_delta_mm=dims.tolist(),identical_mesh=bool(same),watertight=bool(y.is_watertight),positive_volume=bool(y.is_volume),components=len(y.split(only_watertight=False)),volume_delta_percent=float(100*(y.volume/x.volume-1)) if x.volume>0 else None,extent_review=bool(np.max(np.abs(dims))>.1),magnet_fit='NOT_RUN',assembly_fit='NOT_RUN'))
    return dict(reference_sha256=hashlib.sha256(Path(reference).read_bytes()).hexdigest(),revision_sha256=hashlib.sha256(Path(revision).read_bytes()).hexdigest(),objects=rows)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('reference');p.add_argument('revision');p.add_argument('output');a=p.parse_args();Path(a.output).write_text(json.dumps(audit(a.reference,a.revision),indent=2))
