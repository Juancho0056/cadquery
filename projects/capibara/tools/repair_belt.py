#!/usr/bin/env python3
"""Split singular vertex fans without changing triangle coordinates; screen belt candidate."""
import argparse, hashlib, io, json, zipfile
from pathlib import Path
import numpy as np
import scipy.sparse as sp
from scipy.sparse.csgraph import connected_components
import vtk
from vtk.util.numpy_support import numpy_to_vtk, numpy_to_vtkIdTypeArray, vtk_to_numpy

SOURCE='caebca602420338e059db84f6de57dc700243b0143c74c24f9fa957e8ab67e35'

def split_links(v,f):
    n=len(f); c=np.arange(3*n).reshape(n,3); end=c[:,[1,2,0]]
    if f.shape!=(n,3) or not np.isfinite(v).all() or f.min()<0 or f.max()>=len(v) or np.any(f==f[:,[1,2,0]]):
        raise ValueError('Invalid input')
    u=f.ravel(); w=f[:,[1,2,0]].ravel(); a=c.ravel(); b=end.ravel()
    lo=np.minimum(u,w); hi=np.maximum(u,w); order=np.lexsort((hi,lo))
    if len(order)%2 or not np.array_equal(lo[order[::2]],lo[order[1::2]]) or not np.array_equal(hi[order[::2]],hi[order[1::2]]) or np.any((lo[order[1:-1:2]]==lo[order[2::2]])&(hi[order[1:-1:2]]==hi[order[2::2]])):
        raise ValueError('Not exactly two incidences per edge')
    low=np.where(u<w,a,b)[order]; high=np.where(u<w,b,a)[order]
    x=np.r_[low[::2],high[::2]]; y=np.r_[low[1::2],high[1::2]]
    graph=sp.coo_matrix((np.ones(len(x),dtype=np.uint8),(x,y)),shape=(3*n,3*n)).tocsr()
    k,labels=connected_components(graph,directed=False)
    first=np.full(k,3*n,dtype=np.int64);np.minimum.at(first,labels,np.arange(3*n)); source=f.ravel()[first]
    if not np.array_equal(source[labels],f.ravel()):raise ValueError('Incorrect fan mapping')
    counts=np.bincount(source,minlength=len(v));ff=labels.reshape(-1,3);vv=v[source]
    if np.any(counts==0) or not np.array_equal(vv[ff],v[f]):raise ValueError('Unused vertices or changed coordinates')
    faces=order.reshape(-1,2)//3
    same=int((u[order[::2]]==u[order[1::2]]).sum())
    fg=sp.coo_matrix((np.ones(len(faces),dtype=np.uint8),(faces[:,0],faces[:,1])),shape=(n,n)).tocsr()
    nc,_=connected_components(fg,directed=False)
    report={'vertices':len(v),'faces':n,'edges':len(order)//2,'euler':len(v)-len(order)//2+n,'shells':nc,'same_edge_direction':same,'singular_vertices':int((counts>1).sum()),'two_fans':int((counts==2).sum()),'three_fans':int((counts==3).sum()),'added_vertices':len(vv)-len(v)}
    return vv,ff,report

def mesh(v,f):
    p=vtk.vtkPoints();p.SetData(numpy_to_vtk(np.ascontiguousarray(v),deep=True))
    c=vtk.vtkCellArray();c.SetData(numpy_to_vtkIdTypeArray(np.arange(0,3*(len(f)+1),3,dtype=np.int64),deep=True),numpy_to_vtkIdTypeArray(f.astype(np.int64).ravel(),deep=True))
    m=vtk.vtkPolyData();m.SetPoints(p);m.SetPolys(c);return m

def samples(v,f):
    rng=np.random.default_rng(1512);ix=rng.choice(len(f),min(30000,len(f)),replace=False);tri=v[f[ix]]
    return np.concatenate([v,tri.mean(axis=1),(tri[:,0]+tri[:,1])/2])

def distances(a,b):
    loc=vtk.vtkStaticCellLocator();loc.SetDataSet(b);loc.BuildLocator()
    p=[0.,0.,0.];cell=vtk.reference(0);sub=vtk.reference(0);d=vtk.reference(0.);out=[]
    for x in a:
        loc.FindClosestPoint(x,p,cell,sub,d);out.append(float(d)**.5)
    return {'samples':len(out),'max_mm':max(out),'p99_mm':float(np.quantile(out,.99))}

def vol(v,f):
    a,b,c=v.astype(float)[f].transpose(1,0,2)
    return float(np.einsum('ij,ij->i',a,np.cross(b,c)).sum()/6)

def build(archive,output):
    with zipfile.ZipFile(archive) as z:
        raw=z.read('Correa_ensamblaje.npz')
    if hashlib.sha256(raw).hexdigest()!=SOURCE:raise ValueError('Wrong belt source')
    with np.load(io.BytesIO(raw),allow_pickle=False) as a:v,f=a['vertices'],a['faces']
    w,g,old=split_links(v,f);_,_,repaired=split_links(w,g)
    if repaired['singular_vertices'] or repaired['same_edge_direction'] or repaired['shells']!=1 or repaired['euler']!=0:raise ValueError('Repair failed')
    m=mesh(w,g);d=vtk.vtkQuadricDecimation();d.SetInputData(m);d.SetTargetReduction(.8);d.VolumePreservationOn();d.Update()
    o=d.GetOutput();x=vtk_to_numpy(o.GetPoints().GetData()).astype(np.float32);y=vtk_to_numpy(o.GetPolys().GetConnectivityArray()).reshape(-1,3).astype(np.int32)
    _,_,candidate=split_links(x,y)
    a=distances(samples(v,f),mesh(x,y));b=distances(samples(x,y),mesh(v,f))
    dv=100*(vol(x,y)-vol(v,f))/abs(vol(v,f))
    min_double_area=float(np.linalg.norm(np.cross(x[y[:,1]]-x[y[:,0]],x[y[:,2]]-x[y[:,0]]),axis=1).min())
    unique=len(np.unique(x,axis=0))
    if candidate['singular_vertices'] or candidate['same_edge_direction'] or candidate['shells']!=1 or candidate['euler']!=0 or max(a['max_mm'],b['max_mm'])>.05 or abs(dv)>.5 or min_double_area<=0 or unique!=len(x):raise ValueError('Candidate rejected')
    output.mkdir(parents=True,exist_ok=False)
    asset=output/'belt_candidate.npz';np.savez_compressed(asset,vertices=x,faces=y)
    report={'source_sha256':SOURCE,'status':'static screening only; not approved for printing','vtk_version':vtk.vtkVersion.GetVTKVersion(),'original':old,'repaired':repaired,'candidate':candidate,'repair_preserves_exact_triangle_coordinates':True,'original_to_candidate':a,'candidate_to_original':b,'volume_delta_pct':dv,'unique_candidate_positions':unique,'min_double_area_mm2':min_double_area,'candidate_bytes':asset.stat().st_size,'candidate_sha256':hashlib.sha256(asset.read_bytes()).hexdigest()}
    (output/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    return report

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('archive',type=Path);p.add_argument('output',type=Path);a=p.parse_args();print(json.dumps(build(a.archive,a.output),indent=2))
