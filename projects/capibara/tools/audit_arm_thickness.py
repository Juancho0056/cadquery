"""Area-weighted inward chord screening; not a certified minimum wall thickness."""
import numpy as np, vtk, io, zipfile, json, hashlib, argparse
from vtk.util.numpy_support import numpy_to_vtk,numpy_to_vtkIdTypeArray
SOURCE='518bf062d120dcc9346fc8b3c2c32d5e3305f07a2924cdd7464f375dc94d771c'
NAMES=['R13_04R_Hombrera_L.npz','R13_04R_Hombrera_R.npz','R13_04M_Union_L.npz','R13_04M_Union_R.npz','R13_04R_Antebrazo_L.npz','R13_04S_Antebrazo_R.npz','R13_04M_Mano_L.npz','R13_04M_Mano_R.npz']
def mesh(v,f):
    p=vtk.vtkPoints();p.SetData(numpy_to_vtk(np.ascontiguousarray(v,dtype=np.float64),deep=True));c=vtk.vtkCellArray();c.SetData(numpy_to_vtkIdTypeArray(np.arange(0,3*(len(f)+1),3,dtype=np.int64),deep=True),numpy_to_vtkIdTypeArray(f.astype(np.int64).ravel(),deep=True));m=vtk.vtkPolyData();m.SetPoints(p);m.SetPolys(c);return m
def audit(v,f,n=40000):
    m=mesh(v,f);loc=vtk.vtkStaticCellLocator();loc.SetDataSet(m);loc.BuildLocator();tri=v[f];cross=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]);area=np.linalg.norm(cross,axis=1);norm=cross/np.maximum(area[:,None],1e-30)
    rng=np.random.default_rng(1512);ix=rng.choice(len(f),n,p=area/area.sum());r=rng.random((n,2));r[r.sum(1)>1]=1-r[r.sum(1)>1];pts=tri[ix,0]+r[:,0,None]*(tri[ix,1]-tri[ix,0])+r[:,1,None]*(tri[ix,2]-tri[ix,0]);nn=norm[ix]
    tt=vtk.reference(0.);xx=[0.,0.,0.];pc=[0.,0.,0.];sid=vtk.reference(0);cid=vtk.reference(0);th=np.full(n,np.nan);cos=np.full(n,np.nan)
    for i,(p,d) in enumerate(zip(pts,nn)):
        if loc.IntersectWithLine(p-d*.002,p-d*60,1e-8,tt,xx,pc,sid,cid):
            th[i]=np.linalg.norm(np.array(xx)-p);cos[i]=np.dot(norm[int(cid)],d)
    valid=np.isfinite(th)&(cos<-.5);return pts,nn,th,valid,ix
if __name__=='__main__':
    from pathlib import Path
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('output',type=Path);args=p.parse_args();args.output.mkdir(exist_ok=False,parents=True)
    with args.source.open('rb') as f:
        if hashlib.file_digest(f,'sha256').hexdigest()!=SOURCE: raise ValueError('Unexpected source')
    with zipfile.ZipFile(args.source) as z:
        report=[]
        for name in NAMES:
            with np.load(io.BytesIO(z.read(name)),allow_pickle=False) as a:v,f=a['vertices'],a['faces']
            p,nn,t,valid,ix=audit(v,f);vv=t[valid];r={'name':name,'samples':len(t),'valid':len(vv),'min':float(vv.min()),'p01':float(np.quantile(vv,.01)),'p05':float(np.quantile(vv,.05)),'below':{str(x):int((vv<x).sum()) for x in [.4,.8,1.2,1.6,1.8,2.]}}
            report.append(r);np.savez_compressed(args.output/name,points=p,normals=nn,thickness=t,valid=valid,faces=ix)
        (args.output/'report.json').write_text(json.dumps(report,indent=2))
        print(json.dumps(report,indent=2))
