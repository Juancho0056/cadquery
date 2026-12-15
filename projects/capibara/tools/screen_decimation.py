#!/usr/bin/env python3
"""Experimental VTK screening, not a manufacturing certification."""
import argparse, json, hashlib
from pathlib import Path
import numpy as np, vtk
from vtk.util.numpy_support import numpy_to_vtk,numpy_to_vtkIdTypeArray,vtk_to_numpy

def mesh(v,f):
    p=vtk.vtkPoints();p.SetData(numpy_to_vtk(np.ascontiguousarray(v),deep=True))
    c=vtk.vtkCellArray();c.SetData(numpy_to_vtkIdTypeArray(np.arange(0,3*(len(f)+1),3,dtype=np.int64),deep=True),numpy_to_vtkIdTypeArray(f.astype(np.int64).ravel(),deep=True))
    m=vtk.vtkPolyData();m.SetPoints(p);m.SetPolys(c);return m

def topology(f,n):
    es=np.sort(np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),axis=1)
    _,cnt=np.unique(es,axis=0,return_counts=True)
    return {'boundary':int((cnt==1).sum()),'nonmanifold':int((cnt>2).sum()),'euler':int(n-len(cnt)+len(f))}
def distances(a,b):
    loc=vtk.vtkStaticCellLocator();loc.SetDataSet(b);loc.BuildLocator()
    p=[0.,0.,0.];cell=vtk.reference(0);sub=vtk.reference(0);d=vtk.reference(0.);out=[]
    for x in a:
        loc.FindClosestPoint(x,p,cell,sub,d);out.append(float(d)**.5)
    return {'samples':len(out),'max_mm':max(out),'p99_mm':float(np.quantile(out,.99))}
def samples(v,f):
    rng=np.random.default_rng(1512);ix=rng.choice(len(f),min(30000,len(f)),replace=False);tri=v[f[ix]]
    return np.concatenate([v,tri.mean(axis=1),(tri[:,0]+tri[:,1])/2])
def vol(v,f):
    a,b,c=v.astype(float)[f].transpose(1,0,2)
    return float(np.einsum('ij,ij->i',a,np.cross(b,c)).sum()/6)
def screen(asset,output):
    output.mkdir(parents=True,exist_ok=False)
    with np.load(asset,allow_pickle=False) as a:v=a['vertices'];f=a['faces']
    m=mesh(v,f);old=topology(f,len(v))
    report={'status':'screening only; no fit, thickness or self-intersection certification','source_sha256':hashlib.sha256(asset.read_bytes()).hexdigest(),'vtk_version':vtk.vtkVersion.GetVTKVersion(),'attempts':[]}
    for reduction in (.8,.6):
        dec=vtk.vtkQuadricDecimation();dec.SetInputData(m);dec.SetTargetReduction(reduction);dec.VolumePreservationOn();dec.Update()
        o=dec.GetOutput();w=vtk_to_numpy(o.GetPoints().GetData());g=vtk_to_numpy(o.GetPolys().GetConnectivityArray()).reshape(-1,3)
        top=topology(g,len(w));rec={'target_reduction':reduction,'original_faces':len(f),'new_faces':len(g),'original_topology':old,'new_topology':top,'original_to_new':distances(samples(v,f),o),'new_to_original':distances(samples(w,g),m),'volume_delta_pct':100*(vol(w,g)-vol(v,f))/abs(vol(v,f))}
        accepted=top==old and old['boundary']==0 and old['nonmanifold']==0 and max(rec['original_to_new']['max_mm'],rec['new_to_original']['max_mm'])<=.05 and abs(rec['volume_delta_pct'])<=.5
        rec['screen_pass']=bool(accepted);report['attempts'].append(rec)
        if accepted:
            path=output/'candidate.npz';np.savez_compressed(path,vertices=w.astype(np.float32),faces=g.astype(np.int32))
            rec['candidate_bytes']=path.stat().st_size;rec['candidate_sha256']=hashlib.sha256(path.read_bytes()).hexdigest()
            break
    (output/'screening.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
    return report
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('asset',type=Path);p.add_argument('output',type=Path);a=p.parse_args();print(json.dumps(screen(a.asset,a.output),indent=2))
