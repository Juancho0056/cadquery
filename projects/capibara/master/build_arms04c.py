from pathlib import Path
import numpy as np,json,trimesh
from scipy.spatial.transform import Rotation
from scipy.ndimage import distance_transform_edt as edt, gaussian_filter,label
from skimage.measure import marching_cubes
from numba import njit
D=Path(__file__).resolve().parent
exec((D/'audit_magnets.py').read_text().split('B=body')[0])
def load(fn):
 a=np.load(D/fn);return a['vertices'].astype(float),a['faces'].astype(np.int32)
@njit
def raster(v,f,lo,h,shape):
 nx,ny,nz=shape; grid=np.zeros((nx,ny,nz),np.uint8)
 for t in f:
  a,b,c=(v[t[0]]-lo)/h,(v[t[1]]-lo)/h,(v[t[2]]-lo)/h
  e=b-a;g=c-a;det=e[1]*g[2]-e[2]*g[1]
  if abs(det)<1e-10:continue
  for j in range(max(0,int(np.ceil(min(a[1],b[1],c[1])))),min(ny-1,int(np.floor(max(a[1],b[1],c[1]))))+1):
   for k in range(max(0,int(np.ceil(min(a[2],b[2],c[2])))),min(nz-1,int(np.floor(max(a[2],b[2],c[2]))))+1):
    y=j-a[1];z=k-a[2];u=(y*g[2]-z*g[1])/det;w=(e[1]*z-e[2]*y)/det
    if u>=0 and w>=0 and u+w<1:
     i=int(np.ceil(a[0]+u*e[0]+w*g[0]));
     if i<nx:grid[max(0,i),j,k]^=1
 for i in range(1,nx):grid[i]^=grid[i-1]
 return grid.astype(np.bool_)
G=load('armadura_original/P06_07.npz');g=G[0]-(G[0].min(0)+G[0].max(0))/2;g=g@Rotation.from_euler('z',-45,degrees=True).as_matrix().T*.82+[-40.8,1.8,34.2];g[:,1]=3.6-g[:,1];G=(g,G[1][:,::-1]);rows=[]
for side,sign in [('L',-1),('R',1)]:
 A=load(f'Brazal_{side}_ensamblaje.npz');s=next(x for x in read('R12C21A_Report.json')['arm_proposed_seats'] if x['name']=='arm_'+side);c=np.array(s['center']);n=np.array(s['normal']);R=np.stack([n,[0.,1.,0.],np.cross(n,[0.,1.,0.])],axis=1)
 gv=g.copy();gf=G[1];
 if sign==1:gv[:,0]*=-1;gf=gf[:,::-1]
 a=(A[0]-c)@R;gg=(gv-c)@R;h=.14;lo=np.minimum(a.min(0),gg.min(0))-2.1+np.array([.0021,.0037,.0053]);hi=np.maximum(a.max(0),gg.max(0))+2.1;shape=tuple(np.ceil((hi-lo)/h).astype(int)+1)
 am=raster(a,A[1],lo,h,shape);gm=raster(gg,gf,lo,h,shape);ob=np.zeros(shape,bool)
 for name in ['Body_upper','Body_lower','Hand_'+side]:
  vv,ff=body(name);ob|=raster((vv-c)@R,ff.astype(np.int32),lo,h,shape)
 swept=np.maximum.accumulate(ob[::-1],axis=0)[::-1];clear=edt(~swept)*h>.42;gm0=gm.copy();gm&=clear;overlap=am&gm;mask=am|gm;lab,nlab=label(mask);counts=np.bincount(lab.ravel());counts[0]=0;mask=lab==counts.argmax();print(side,'vol overlap',overlap.sum()*h**3,'glove',gm.sum()*h**3,flush=True)
 if overlap.sum()*h**3<15:raise RuntimeError('Union insuficiente '+side)
 field=gaussian_filter((edt(mask)-edt(~mask))*h,.65)
 xx=lo[0]+np.arange(shape[0])*h;yy=lo[1]+np.arange(shape[1])*h;zz=lo[2]+np.arange(shape[2])*h;rad=np.sqrt(yy[None,:,None]**2+zz[None,None,:]**2);ax=xx[:,None,None];cut=np.minimum(np.minimum(3.10-rad,5.0-ax),ax+2.0);field=np.minimum(field,-cut)
 verts,faces,_,_=marching_cubes(field,0,spacing=(h,h,h),allow_degenerate=False);verts=(verts+lo)@R.T+c;m=trimesh.Trimesh(verts,faces,process=False);trimesh.repair.fix_normals(m);assert m.is_watertight and m.is_winding_consistent and len(m.split(only_watertight=False))==1
 np.savez_compressed(D/f'Brazo_Completo_{side}_R13_04C.npz',vertices=m.vertices,faces=m.faces)
 row={'side':side,'source_glove':'P06_07 reflejado en Y' if side=='L' else 'P06_07 reflejado en X e Y (P06_08 par original)','scale_glove':.82,'voxel_mm':h,'overlap_mm3':float(overlap.sum()*h**3),'removed_glove_mm3':float((gm0&~gm).sum()*h**3),'bounds':m.bounds.tolist(),'dimensions':m.extents.tolist(),'volume':float(m.volume),'vertices':len(m.vertices),'faces':len(m.faces),'watertight':m.is_watertight,'winding':m.is_winding_consistent,'components':1,'clearance_target_mm':.42,'discarded_voxels':int((am|gm).sum()-mask.sum())};rows.append(row);print(row,flush=True)
(D/'R13_04C_Report.json').write_text(json.dumps(rows,indent=2))
