import sys, json, hashlib, zipfile
from pathlib import Path
import numpy as np
from lxml import etree as E
import vtk
from vtk.util.numpy_support import numpy_to_vtk,numpy_to_vtkIdTypeArray
from scipy.interpolate import RegularGridInterpolator
from shapely.geometry import Polygon, Point
Q=lambda n:'{http://schemas.microsoft.com/3dmanufacturing/core/2015/02}'+n
CX=.018711
RIGHT=[(0,49.8),(1.9,49.8),(2.6,51.8),(6.8,53.2),(10.2,52.7),(14.8,50.5),(18,47.1),(20.9,42.3),(23,36.9),(19.2,35.9),(18.8,37.1),(17.4,34),(15.9,30.4),(13.7,26.6),(12.2,25.15),(9.2,25.15),(7.8,25.5),(7.8,29.0),(5.5,32.75),(0,32.75)]
OUTLINE=[(x+CX,z) for x,z in RIGHT]+[(-x+CX,z) for x,z in RIGHT[-2:0:-1]]
def read_objects(path):
    with zipfile.ZipFile(path) as f: root=E.fromstring(f.read('3D/3dmodel.model'))
    result={}
    for ob in root.find(Q('resources')).findall(Q('object')):
        m=ob.find(Q('mesh'))
        if m is None: continue
        v=np.array([[float(a.get(k)) for k in ('x','y','z')] for a in m.find(Q('vertices'))]); t=np.array([[int(a.get(k)) for k in ('v1','v2','v3')] for a in m.find(Q('triangles'))])
        result[int(ob.get('id'))]=(v,t)
    return result

def locator(v,f):
    pts=vtk.vtkPoints();pts.SetData(numpy_to_vtk(v.astype('float64'),deep=True));cells=vtk.vtkCellArray();cells.SetData(numpy_to_vtkIdTypeArray(np.arange(0,len(f)*3+1,3,dtype=np.int64),deep=True),numpy_to_vtkIdTypeArray(f.astype('int64').ravel(),deep=True));pd=vtk.vtkPolyData();pd.SetPoints(pts);pd.SetPolys(cells);loc=vtk.vtkStaticCellLocator();loc.SetDataSet(pd);loc.BuildLocator();return loc

def rear(locators,x,z):
    hits=[]
    for loc in locators:
        a=[0.,0.,0.];pc=[0.,0.,0.];t=vtk.mutable(0.);s=vtk.mutable(0)
        if loc.IntersectWithLine((x,60,z),(x,-60,z),1e-7,t,a,pc,s):hits.append(a[1])
    return max(hits) if hits else float('nan')

def measure(path):
    objs=read_objects(path); locs=[locator(*objs[i]) for i in (2,4,7,8)]
    xs=np.arange(-25,25.01,2.5)+CX; zs=np.arange(24,55.01,2.0)
    values=np.array([[rear(locs,x,z) for x in xs] for z in zs]);
    for row in values:
        ok=np.isfinite(row); row[:]=np.interp(xs,xs[ok],row[ok])
    values=np.maximum(values,values[:,::-1]);
    ip=RegularGridInterpolator((zs,xs),values)
    poly=Polygon(OUTLINE); deltas=[]; misses=0
    for z in np.arange(25.2,53.21,.5):
        for x in np.arange(-23,23.01,.5)+CX:
            if not poly.covers(Point(x,z)):continue
            r=rear(locs,x,z)
            if np.isfinite(r):deltas.append(r-float(ip((z,x))))
            else:misses+=1
    print('sample error max',max(deltas),'p95',np.percentile(deltas,95),'missing',misses,flush=True)
    for z in np.arange(25.15,53.21,.4):
        for x in np.arange(-23,23.01,.4)+CX:
            if not poly.covers(Point(x,z)):continue
            r=rear(locs,x,z)
            if not np.isfinite(r): continue
            iz=np.searchsorted(zs,z)-1; ix=np.searchsorted(xs,x)-1
            delta=max(0,r-float(ip((z,x))))
            if delta>0:values[iz:iz+2,ix:ix+2]+=delta
    values=np.maximum(values,values[:,::-1]);
    values+=.65
    centers=[]
    for x in (CX-9.4,CX+9.4):
        z=34.5;y=rear(locs,x,z);dx=(rear(locs,x+.1,z)-rear(locs,x-.1,z))/.2;dz=(rear(locs,x,z+.1)-rear(locs,x,z-.1))/.2;n=np.array([-dx,1,-dz]);n/=np.linalg.norm(n);centers.append({'center':[x,y,z],'normal':n.tolist()})
    return {'source_sha256':hashlib.sha256(Path(path).read_bytes()).hexdigest(),'units':'mm','x':xs.tolist(),'z':zs.tolist(),'rear':values.tolist(),'magnets':centers,'bounds':{str(i):[v.min(0).tolist(),v.max(0).tolist()] for i,(v,f) in objs.items()},'sample_count':len(deltas),'missing_samples':misses}
if __name__=='__main__':
    data=measure(sys.argv[1]);Path(sys.argv[2]).write_text(json.dumps(data,indent=2));print('measured',data['magnets'],flush=True)
