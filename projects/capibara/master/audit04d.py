from pathlib import Path
import numpy as np,json
from scipy.ndimage import distance_transform_edt as edt
from numba import njit
D=Path(__file__).resolve().parent
exec((D/'audit_magnets.py').read_text().split('B=body')[0]);exec('@njit'+(D/'build_arms04c.py').read_text().split('@njit')[1].split('G=load')[0])
def load(fn):
 with np.load(D/fn) as a:return a['vertices'].astype(float),a['faces'].astype(np.int32)
h=.35;lo=np.array([-65,-24,15])+[.013,.022,.031];shape=(372,139,180)
fixed={}
for k in ['Body_upper','Body_lower','Hand_L','Hand_R']:
 v,f=body(k);fixed[k]=(v,f.astype(np.int32))
for k in ['R13_02D_Pechera.npz','Correa_ensamblaje.npz']:fixed[k]=load(k)
for k,nm in [('P01_01','R12C19J4_Casco.npz'),('P01_02','R12C19J3_Mascara.npz'),('P03_02','R12C20B_Espalda.npz'),('P03_03','armadura_original/P03_03.npz'),('P03_04','armadura_original/P03_04.npz')]:
 v,f=armor(k,nm);fixed[k]=(v,f.astype(np.int32))
for side in 'LR':fixed['Brazal_'+side]=load(f'Brazal_{side}_ensamblaje.npz')
fixed={k:raster(v,f,lo,h,shape) for k,(v,f) in fixed.items()};rows=read('R13_04D_Propuesta.json')
for row in rows:
 m=raster(*load(row['file']),lo,h,shape);row['overlap_mm3_sampled']={k:round(float((m&v).sum()*h**3),2) for k,v in fixed.items() if (m&v).any()};row['voxel_mm']=h;print(row['group'],row['side'],row['overlap_mm3_sampled'],flush=True)
(D/'R13_04D_Propuesta.json').write_text(json.dumps(rows,indent=2))
