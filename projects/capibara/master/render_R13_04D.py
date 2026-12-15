from pathlib import Path
import numpy as np,json
from numba import njit
from PIL import Image,ImageDraw,ImageFont
D=Path(__file__).resolve().parent
exec((D/'audit_magnets.py').read_text().split('B=body')[0])
def load(fn):
 with np.load(D/fn) as d:return d['vertices'].astype(float),d['faces']
M=[]
for s in read('Body_validation.json')['parts']:
 name=s['name']
 if name=='Waist_key':continue
 M.append((body(name), (163,119,78) if name not in ('Eye_L','Eye_R','Nose_mouth') else (39,31,28)))
for ident,fn,col in [('P03_01','R13_02D_Pechera.npz',(216,166,58)),('P06_05','Brazal_L_ensamblaje.npz',(145,36,48)),('P06_06','Brazal_R_ensamblaje.npz',(145,36,48)),('P05_02','Bota_L_ensamblaje.npz',(145,36,48)),('P05_03','Bota_R_ensamblaje.npz',(145,36,48)),('P05_01','Correa_ensamblaje.npz',(145,36,48))]:M.append((load(fn),col))
for ident,fn,col in [('P03_02','R12C20B_Espalda.npz',(115,122,137)),('P05_04','R12C20C_Amarilla.npz',(216,166,58)),('P01_01','R12C19J4_Casco.npz',(145,36,48)),('P01_02','R12C19J3_Mascara.npz',(216,166,58)),('P01_03','armadura_original/P01_03.npz',(145,36,48)),('P01_04','armadura_original/P01_04.npz',(145,36,48)),('P03_03','armadura_original/P03_03.npz',(145,36,48)),('P03_04','armadura_original/P03_04.npz',(145,36,48))]:M.append((armor(ident,fn),col))
for group in ('Hombrera','Guante'):
 for side in 'LR':M.append((load(f'R13_04D_{group}_{side}.npz'),(177,43,52) if group=='Hombrera' else (128,27,38)))
@njit
def draw(v,f,col,depth,img):
 H,W=depth.shape
 for t in f:
  a,b,c=v[t[0]],v[t[1]],v[t[2]];e=b-a;g=c-a;det=e[0]*g[1]-e[1]*g[0]
  if abs(det)<1e-8:continue
  nx=e[1]*g[2]-e[2]*g[1];ny=e[2]*g[0]-e[0]*g[2];nz=det;norm=np.sqrt(nx*nx+ny*ny+nz*nz)
  # visible surface direction toward camera is +z; use consistent facing for shading
  sign=1. if nz>0 else -1.;shade=.54+.46*max(0.,sign*(-.35*nx-.45*ny+.82*nz)/norm)
  for y in range(max(0,int(np.ceil(min(a[1],b[1],c[1])))),min(H-1,int(np.floor(max(a[1],b[1],c[1]))))+1):
   for x in range(max(0,int(np.ceil(min(a[0],b[0],c[0])))),min(W-1,int(np.floor(max(a[0],b[0],c[0]))))+1):
    dx=x-a[0];dy=y-a[1];u=(dx*g[1]-dy*g[0])/det;w=(e[0]*dy-e[1]*dx)/det
    if u>=-1e-7 and w>=-1e-7 and u+w<=1.0000001:
     z=a[2]+u*e[2]+w*g[2]
     if z>depth[y,x]:
      depth[y,x]=z
      for k in range(3):img[y,x,k]=int(col[k]*shade)
W=600;H=720;S=5.5
canvas=Image.new('RGB',(W*3,H+85),(235,237,240));d=ImageDraw.Draw(canvas)
font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',23);small=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',16)
for i,(ang,title) in enumerate([(0,'Frente'),(180,'Espalda (referencia)'),(115,'Vista lateral trasera')]):
 a=np.radians(ang);toward=np.array([np.sin(a),-np.cos(a),.10]);toward/=np.linalg.norm(toward);right=np.cross([0.,0.,1.],toward);right/=np.linalg.norm(right);up=np.cross(toward,right)
 # front camera x-axis should positive; up remains positive
 R=np.stack([right,-up,toward],axis=1);depth=np.full((H,W),-1e10);img=np.full((H,W,3),[235,237,240],dtype=np.uint8)
 for (v,f),col in M:
  w=(v-np.array([0,0,46]))@R;w[:,:2]*=S;w[:,0]+=W/2;w[:,1]+=H/2;draw(w,f,np.array(col),depth,img)
 canvas.paste(Image.fromarray(img),(i*W,45));d.text((i*W+20,10),title,fill=(35,42,51),font=font)
d.text((20,H+48),'R13.04D · estudio de montaje, piezas originales sin fusionar · NO imprimir · espaldar gris de referencia',fill=(45,52,61),font=small)
canvas.save(D/'R13_04D_Propuesta.png')
