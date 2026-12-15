from pathlib import Path
D=Path(__file__).resolve().parent
import numpy as np, trimesh, json, shapely
from shapely.geometry import Polygon
from scipy.spatial import cKDTree
r=json.loads((D/'R13_02B_Report.json').read_text());q=np.load(D/'R13_02B_Pechera.npz');v=q['vertices'].astype(float);f=q['faces'];m=trimesh.Trimesh(v,f,process=False);t=v[f];n=m.face_normals
# Smooth normals for the face of the hexagon only, preserving its actual curvature and sharp edges.
poly=Polygon([(-4.,53.1),(3.1,53.1),(7.4,46.2),(3.2,39.1),(-4.2,39.1),(-8.3,46.2)])
q2=t[:,:,[0,2]];inside=shapely.contains_xy(poly,q2[:,:,0],q2[:,:,1]).all(1);cent=t.mean(1)
def terms(x,z):
 x=(x+.5)/7;z=(z-46)/7;return np.stack([np.ones_like(x),z,z*z,z**3,z**4,x*x,x*x*z,x*x*z*z,x**4],axis=-1)
# Select foremost surface near existing fitted face, using prior generated fit data independently from shading.
sel=inside&(n[:,1]<-.5);ids=np.flatnonzero(sel);A=terms(cent[ids,0],cent[ids,2]);b=cent[ids,1];w=np.ones(len(b));
# Robust reject back surfaces by fitting to front-most subset near expected curve.
seed=-36.3+.30*(cent[ids,2]-46)+.021*(cent[ids,2]-46)**2;good=abs(b-seed)<.7;ids=ids[good];A=A[good];b=b[good];w=np.ones(len(b))
for i in range(8):
 coef=np.linalg.lstsq(A*w[:,None],b*w,rcond=None)[0];w=np.sqrt(np.minimum(1,.018/np.maximum(abs(A@coef-b),1e-9)))
loop=np.zeros((len(f),3,3),np.float32);x=t[ids,:,0];z=t[ids,:,2];y=terms(x,z)@coef;dyx=(terms(x+.001,z)-terms(x-.001,z))@coef/.002;dyz=(terms(x,z+.001)-terms(x,z-.001))@coef/.002;nn=np.stack([dyx,-np.ones_like(x),dyz],axis=2);nn/=np.linalg.norm(nn,axis=2)[:,:,None];ok=(abs(y-t[ids,:,1]).max(1)<.1)&(np.sum(nn*n[ids,None,:],axis=2).min(1)>.90);loop[ids[ok]]=nn[ok];counts={'hex_faces':int(sum(ok))}
# Use exact cylindrical and floor normals for regular seat geometry already present in 02A; do not modify coordinates.
for row in r['seats']:
 c=np.array(row['center']);axis=np.array(row['normal']);u=np.array([1.,0,0]);u-=axis*(axis@u);u/=np.linalg.norm(u);R=np.column_stack([u,np.cross(axis,u),axis]);p=(t-c)@R;rad=np.linalg.norm(p[:,:,:2],axis=2);z=p[:,:,2];mouth=row['mouth_mm'];floor=row['floor_mm'];counts[row['name']]={}
 for kind in ['floor','wall','chamfer','flange']:
  if kind=='floor':sel=(abs(z-floor).max(1)<.0001)&(rad.max(1)<3.101);nn=np.broadcast_to(-axis,(sel.sum(),3,3)).copy()
  elif kind=='wall':sel=(abs(rad-3.1).max(1)<.0001)&(z.min(1)>=mouth+.3-.0001)&(z.max(1)<=floor+.0001);pp=p[sel];nn=np.concatenate([-pp[:,:,:2]/3.1,np.zeros((*pp.shape[:2],1))],axis=2)@R.T
  elif kind=='chamfer':sel=(abs(rad+z-(3.4+mouth)).max(1)<.0001)&(z.min(1)>=mouth-.0001)&(z.max(1)<=mouth+.3+.0001);pp=p[sel];nn=np.concatenate([-pp[:,:,:2]/np.linalg.norm(pp[:,:,:2],axis=2)[:,:,None],-np.ones((*pp.shape[:2],1))],axis=2)@R.T;nn/=np.linalg.norm(nn,axis=2)[:,:,None]
  else:sel=(abs(z-mouth).max(1)<.0001)&(rad.min(1)>=3.4-.0001)&(rad.max(1)<=3.75+.0001);nn=np.broadcast_to(-axis,(sel.sum(),3,3)).copy()
  ii=np.flatnonzero(sel);valid=np.sum(nn*n[ii,None,:],axis=2).min(1)>.90;loop[ii[valid]]=nn[valid];counts[row['name']][kind]=int(valid.sum())
np.savez_compressed(D/'R13_02B_Normales.npz',loops=loop.reshape(-1,3));r['shading']=counts;(D/'R13_02B_Report.json').write_text(json.dumps(r,indent=2));print(counts)
