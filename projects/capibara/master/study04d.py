from pathlib import Path
import numpy as np,json,trimesh
from scipy.spatial.transform import Rotation
from scipy.ndimage import distance_transform_edt as edt
from numba import njit
D=Path(__file__).resolve().parent
exec((D/'audit_magnets.py').read_text().split('B=body')[0])
exec('@njit'+(D/'build_arms04c.py').read_text().split('@njit')[1].split('G=load')[0])
def load(fn):
 with np.load(D/fn) as a:return a['vertices'].astype(float),a['faces'].astype(np.int32)
def orig(i):return load(f'armadura_original/P06_{i:02}.npz')
h=.5;lo=np.array([-70.,-45.,10.])+[.019,.023,.037];shape=(151,181,181)
fixed=[]
for k in ['Body_upper','Body_lower','Hand_L','Hand_R']:
 v,f=body(k);fixed.append((v,f.astype(np.int32)))
for k in ['R13_02D_Pechera.npz','Correa_ensamblaje.npz','Bota_L_ensamblaje.npz','Bota_R_ensamblaje.npz']: fixed.append(load(k))
for k,nm in [('P01_01','R12C19J4_Casco.npz'),('P01_02','R12C19J3_Mascara.npz'),('P01_03','armadura_original/P01_03.npz'),('P01_04','armadura_original/P01_04.npz'),('P03_02','R12C20B_Espalda.npz'),('P05_04','R12C20C_Amarilla.npz'),('P03_03','armadura_original/P03_03.npz'),('P03_04','armadura_original/P03_04.npz')]:
 v,f=armor(k,nm);fixed.append((v,f.astype(np.int32)))
ob=np.zeros(shape,bool)
for v,f in fixed:ob|=raster(v,f,lo,h,shape)
a=load('Brazal_L_ensamblaje.npz');ab=raster(*a,lo,h,shape)
hand=body('Hand_L');hb=raster(hand[0],hand[1].astype(np.int32),lo,h,shape)
arm_dist=edt(~ab)*h;hand_dist=edt(~hb)*h

def sample(i):
 v,f=orig(i);c=(v.min(0)+v.max(0))/2;v=v-c
 l=v.min(0)-.9+np.array([.019,.023,.037]);hh=1.;sh=tuple(np.ceil((v.max(0)-l+.8)/hh).astype(int)+1);g=raster(v,f,l,hh,sh);pts=np.argwhere(g)*hh+l;return v,f,pts

def search(ids,kind):
 best=[]
 for ident in ids:
  v,f,pts=sample(ident)
  if kind=='shoulder':
   rots=[(0,y,z) for y in [-30,0,30] for z in [0,180]]; centers=[(x,y,z) for x in np.arange(-43,-30,3.) for y in [0,3] for z in np.arange(59,74,3.)];scales=[1.,.85]
  else:
   rots=[(x,0,z) for x in [90,-90] for z in [-20,0,20,160,180,200]];centers=[(x,y,z) for x in np.arange(-46,-36,2.) for y in [-2,1,4] for z in np.arange(28,35,2.)];scales=[1.]
  for rot in rots:
   R=Rotation.from_euler('xyz',rot,degrees=True).as_matrix()
   for scale in scales:
    s=pts@R.T*scale
    for center in centers:
     q=np.clip(np.rint((s+center-lo)/h).astype(int),0,np.array(shape)-1);ix=tuple(q.T);co=np.mean(ob[ix]);ca=np.mean(ab[ix]);near=np.quantile(arm_dist[ix],.03);dh=np.quantile(hand_dist[ix],.03)
     if kind=='shoulder':score=co*180+ca*140+abs(near-.8)*2+abs(center[2]-65)*.4+abs(center[0]+37)*.18+abs(center[1]-1)*.1+(1-scale)*10
     else:score=co*180+ca*120+abs(near-.6)*2+abs(dh-.5)*3+abs(center[2]-32)*.35+abs(center[0]+41)*.2+abs(center[1]-1)*.12
     if len(best)<8 or score<best[-1][0]:
      best.append((float(score),ident,rot,scale,center,float(co),float(ca),float(near),float(dh)));best=sorted(best,key=lambda x:x[0])[:8]
 print(kind,best,flush=True);return best
sh=search([2,1],'shoulder');gl=search([7,8],'glove');alt=search([3,4],'shoulder')
(D/'R13_04D_Poses_candidatas.json').write_text(json.dumps({'shoulder':sh,'glove':gl,'alternative_03_04':alt,'method':'voxel sampled at 1 mm, fixed .5 mm; provisional, no physical mount'},indent=2))
