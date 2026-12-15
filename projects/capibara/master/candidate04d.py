from pathlib import Path
import numpy as np,json
from scipy.spatial.transform import Rotation
D=Path(__file__).resolve().parent
exec((D/'audit_magnets.py').read_text().split('B=body')[0])
def load(fn):
 with np.load(D/fn) as d:return d['vertices'].astype(float),d['faces']
S=np.diag([-1,1,1]);rows=[]
for group,ids,rot,scale,center in [('Hombrera',(2,1),(0,0,90),.78,(-40,0,61)),('Guante',(7,8),(90,10,-10),1.,(-41.5,-1.5,34)),('Alternativa',(4,3),(0,0,0),.85,(-37,0,68))]:
 R=Rotation.from_euler('xyz',rot,degrees=True).as_matrix();c=np.array(center,float)
 for i,(side,ident) in enumerate(zip('LR',ids)):
  v,f=load(f'armadura_original/P06_{ident:02}.npz');original_center=(v.min(0)+v.max(0))/2;v-=original_center
  Q=R if not i else S@R@S;cc=c if not i else S@c
  v=v@Q.T*scale+cc;fn=f'R13_04D_{group}_{side}.npz';np.savez_compressed(D/fn,vertices=v,faces=f)
  rows.append(dict(group=group,side=side,source=f'P06_{ident:02}',file=fn,scale=scale,rotation=Q.tolist(),center=cc.tolist(),bounds=[v.min(0).tolist(),v.max(0).tolist()]))
(D/'R13_04D_Propuesta.json').write_text(json.dumps(rows,indent=2))
# use existing renderer, swap arms and append candidates, split color; same meshes as master.
s=(D/'render_R13_04C.py').read_text().replace('Brazo_Completo_L_R13_04C.npz','Brazal_L_ensamblaje.npz').replace('Brazo_Completo_R_R13_04C.npz','Brazal_R_ensamblaje.npz')
s=s.replace('@njit\ndef draw',"for group in ('Hombrera','Guante'):\n for side in 'LR':M.append((load(f'R13_04D_{group}_{side}.npz'),(177,43,52) if group=='Hombrera' else (128,27,38)))\n@njit\ndef draw")
s=s.replace('R13.04C · brazos con puños integrados, sin base · gris = espaldar R12C20B provisional · colores ilustrativos','R13.04D · estudio de montaje, piezas originales sin fusionar · NO imprimir · espaldar gris de referencia').replace('R13_04C_Ensamblaje.png','R13_04D_Propuesta.png')
(D/'render_R13_04D.py').write_text(s)
