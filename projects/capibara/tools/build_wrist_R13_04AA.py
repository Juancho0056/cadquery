#!/usr/bin/env python3
"""R13.04AA: new radial-section shell reconstruction; visual candidate only."""
import argparse, hashlib, io, json
from pathlib import Path
import numpy as np, vtk, trimesh
from vtk.util.numpy_support import numpy_to_vtk,numpy_to_vtkIdTypeArray,vtk_to_numpy
from scipy import ndimage as ndi
from scipy.ndimage import map_coordinates
from skimage.measure import marching_cubes
SOURCES={'L':('R13_04R_Antebrazo_L.npz','a843b4bfac3bbfacc8c0b0cfb9a21494ba19e0fb1a4356eb0b90aefb14de38e0'),'R':('R13_04S_Antebrazo_R.npz','a6d3f50c2caa5eaa9cca8b93bb2dcd38a642661a6e35e383f68ed5b6151802a8')}
def load(folder,side):
    name,expected=SOURCES[side];raw=(folder/name).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=expected:raise ValueError('Wrong source NPZ; run git lfs pull')
    with np.load(io.BytesIO(raw),allow_pickle=False) as a:return a['vertices'],a['faces']
def mesh(v,f):
    p=vtk.vtkPoints();p.SetData(numpy_to_vtk(np.ascontiguousarray(v),deep=True));c=vtk.vtkCellArray();c.SetData(numpy_to_vtkIdTypeArray(np.arange(0,3*(len(f)+1),3,dtype=np.int64),deep=True),numpy_to_vtkIdTypeArray(f.astype(np.int64).ravel(),deep=True));m=vtk.vtkPolyData();m.SetPoints(p);m.SetPolys(c);return m
def voxel(v,f,h=.15):
    lo=np.floor((v.min(0)-3)/h)*h;hi=np.ceil((v.max(0)+3)/h)*h;sh=np.rint((hi-lo)/h).astype(int)+1
    im=vtk.vtkImageData();im.SetSpacing(h,h,h);im.SetOrigin(*lo);im.SetDimensions(*sh);im.AllocateScalars(vtk.VTK_UNSIGNED_CHAR,1);vtk_to_numpy(im.GetPointData().GetScalars())[:]=1
    st=vtk.vtkPolyDataToImageStencil();st.SetInputData(mesh(v,f));st.SetOutputOrigin(*lo);st.SetOutputSpacing(h,h,h);st.SetOutputWholeExtent(im.GetExtent());st.Update();fil=vtk.vtkImageStencil();fil.SetInputData(im);fil.SetStencilConnection(st.GetOutputPort());fil.SetBackgroundValue(0);fil.Update()
    a=vtk_to_numpy(fil.GetOutput().GetPointData().GetScalars()).reshape(tuple(sh),order='F').astype(bool)
    return a,lo
def smooth(t):
    t=np.clip(t,0,1);return t*t*(3-2*t)
def win(t,a,b,c,d):return smooth((t-a)/(b-a))*smooth((d-t)/(d-c))
def reconstruct(v,f,h=.15):
    a,lo=voxel(v,f,h);sh=a.shape;x,y,z=np.ogrid[0:sh[0],0:sh[1],0:sh[2]];x=x*h+lo[0];y=y*h+lo[1];z=z*h+lo[2]
    din=ndi.distance_transform_edt(a).astype('f4');dout=ndi.distance_transform_edt(~a).astype('f4');s=np.where(a,.5-din,dout-.5)*h;del din,dout
    center=-43.;nang=360;theta=np.arange(nang)*2*np.pi/nang;rad=np.arange(0,25,.075)
    xx=(center+np.cos(theta)[:,None]*rad[None,:]-lo[0])/h;yy=(np.sin(theta)[:,None]*rad[None,:]-lo[1])/h
    outer=np.zeros((nang,sh[2]),'f4')
    for k in range(sh[2]):
        occ=map_coordinates(a[:,:,k].astype('f4'),[xx,yy],order=1,mode='constant')>.5
        outer[:,k]=np.max(np.where(occ,rad[None,:],0),axis=1)
    envelope=ndi.maximum_filter(outer,size=(11,13),mode=('wrap','nearest'))
    envelope=ndi.gaussian_filter(envelope,(5,4),mode=('wrap','nearest'))
    r=np.sqrt((x-center)**2+y*y);ang=np.mod(np.arctan2(y,x-center),2*np.pi)*nang/(2*np.pi)
    t=np.broadcast_to(ang,sh);k=np.broadcast_to(np.arange(sh[2])[None,None,:],sh)
    ro=map_coordinates(outer,[t,k],order=1,mode='wrap');rt=map_coordinates(envelope,[t,k],order=1,mode='wrap')
    pr1=np.sqrt((y+.5)**2+(z-35.5)**2);pr2=np.sqrt((x+44.5)**2+(y+7.5)**2)
    mask=smooth((-x-40.8)/2.6)*win(z,29.0,30.8,48.5,50.7)
    mask=mask*(1-smooth((5.45-pr1)/.8)*smooth((-x-52.5)/1.1))
    mask=mask*(1-smooth((5.7-pr2)/.65)*smooth((42.5-z)/1.4))
    rt=np.maximum(ro,rt+.65);rt=np.minimum(rt,ro+2.8)
    shell=np.maximum(ro-.23-r,r-(ro+(rt-ro)*mask))
    shell=np.maximum(shell,(.01-mask)*5);shell=np.maximum(shell,(.3-ro)*2)
    field=np.minimum(s,shell)
    rr=np.sqrt(((x+46.85)/3.8)**2+((y+.1)/3.4)**2)
    w2=smooth((1-rr)/.24)*win(z,28.7,29.05,31.8,33.05)
    plane2=z-(31.45-.28*(x+47));field=field+np.minimum(0,plane2-field)*w2
    blend=smooth((r-ro+.35)/.5)*mask
    sm=ndi.gaussian_filter(field,.35/h);field=field+(sm-field)*blend
    field=ndi.gaussian_filter(field.astype('f4'),.60)
    vv,ff,_,_=marching_cubes(field,0,spacing=(h,h,h),allow_degenerate=False,gradient_direction='ascent');vv=vv.astype(float)+lo
    tm=trimesh.Trimesh(vv,ff,process=False)
    if tm.volume<0:ff=ff[:,::-1];tm=trimesh.Trimesh(vv,ff,process=False)
    comps=tm.split(only_watertight=False);main=max(comps,key=lambda a:abs(a.volume))
    discarded=[float(c.volume) for c in comps if c is not main]
    if any(abs(x)>.05 for x in discarded):raise ValueError('Large separated component; review required')
    vv=np.asarray(main.vertices).copy();ff=np.asarray(main.faces).copy()
    x,y,z=vv.T;p1=np.hypot(y+.5,z-35.5);p2=np.hypot(x+44.5,y+7.5)
    guard=np.maximum.reduce([smooth((5.1-p1)/.35)*smooth((-x-53.2)/.5),smooth((4.9-p2)/.35)*smooth((42-z)/2),smooth((28.6-z)/.6)])
    loc=vtk.vtkStaticCellLocator();loc.SetDataSet(mesh(v,f));loc.BuildLocator();pt=[0.,0.,0.];cell=vtk.reference(0);sub=vtk.reference(0);ds=vtk.reference(0.)
    for i in np.flatnonzero(guard>0):
        loc.FindClosestPoint(vv[i],pt,cell,sub,ds)
        if float(ds)<.20**2:vv[i]+=(np.array(pt)-vv[i])*guard[i]*.85
    result=trimesh.Trimesh(vv,ff,process=False)
    if not result.is_watertight or not result.is_winding_consistent or result.volume<=0 or result.area_faces.min()<=0 or len(np.unique(vv,axis=0))!=len(vv):raise ValueError('Invalid reconstruction')
    return vv,ff,discarded
def locator(v,f):
    l=vtk.vtkStaticCellLocator();l.SetDataSet(mesh(v,f));l.BuildLocator();return l
def hit(l,p,d):
    t=vtk.reference(0.);x=[0.,0.,0.];pc=[0.,0.,0.];s=vtk.reference(0);c=vtk.reference(0)
    if l.IntersectWithLine(p,np.asarray(p)+np.asarray(d)*60,1e-8,t,x,pc,s,c):return np.asarray(x)
    return None
def seats(v,f,w,g):
    l=locator(v,f);ll=locator(w,g);report={}
    for role in ['lateral','superior','peg']:
        ds=[];miss=0
        for radius in [0,1,2,2.8,3.3,3.8]:
            for t in np.linspace(0,2*np.pi,32,endpoint=False):
                a,b=radius*np.cos(t),radius*np.sin(t)
                if role=='lateral':p=[-65,-.5+a,35.5+b];d=[1,0,0]
                elif role=='superior':p=[-44.5+a,-7.5+b,60];d=[0,0,-1]
                else:p=[-49+a,b,18];d=[0,0,1]
                x=hit(l,p,d);y=hit(ll,p,d)
                if (x is None)!=(y is None):miss+=1
                elif x is not None:ds.append(float(np.linalg.norm(x-y)))
        report[role]={'hits':len(ds),'misses_changed':miss,'max_mm':max(ds),'p95_mm':float(np.quantile(ds,.95))}
    if any(report[k]['misses_changed'] or report[k]['max_mm']>.04 for k in ('lateral','superior')):raise ValueError('Magnetic reference gate failed')
    return report
def main(folder,out):
    v,f=load(folder,'L');rv,rf=load(folder,'R')
    if not(np.array_equal(v*[-1,1,1],rv) and np.array_equal(f[:,[0,2,1]],rf)):raise ValueError('Mirror mismatch')
    w,g,discarded=reconstruct(v,f);report=seats(v,f,w,g)
    out.mkdir(parents=True,exist_ok=False)
    p=out/'forearm_L_candidate.npz';np.savez_compressed(p,vertices=w,faces=g)
    m=trimesh.Trimesh(w,g,process=False)
    info={'revision':'R13.04AA','status':'VISUAL ONLY; not print approved','source_left_sha256':SOURCES['L'][1],'source_right_sha256':SOURCES['R'][1],'asset_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'vertices':len(w),'faces':len(g),'volume_mm3':float(m.volume),'discarded_signed_volumes_mm3':discarded,'reference_rays':report}
    (out/'manifest.json').write_text(json.dumps(info,indent=2),encoding='utf-8');print(json.dumps(info,indent=2))
if __name__=='__main__':
    project=Path(__file__).resolve().parent.parent
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--master',type=Path,default=project/'master');p.add_argument('--output',type=Path,default=project/'generated'/'R13_04AA');a=p.parse_args();main(a.master,a.output)
