import os, json, io, zipfile, numpy as np, trimesh
from scipy.ndimage import distance_transform_edt, map_coordinates
from numba import njit
from pathlib import Path
P=Path(__file__).parent
z=zipfile.ZipFile('/mnt/data/Capibara_R13_04J_Maestro_Brazos_Magneticos.zip')
poses={**json.loads(z.read('R12C19J1_Poses.json'))['poses'],**json.loads(z.read('R12C19J5_Poses.json'))['poses']}
meshes={}
for i,n in enumerate(['R12C19J4_Casco.npz','R12C19J3_Mascara.npz','armadura_original/P01_03.npz','armadura_original/P01_04.npz'],1):
 k=f'P01_{i:02d}'; d=np.load(io.BytesIO(z.read(n))); p=poses[k]; meshes[k]=trimesh.Trimesh(d['vertices'].astype(float)@np.array(p['R']).T+np.array(p['t']),d['faces'],process=False)
for n in ['Body_upper','Ear_L','Ear_R','Eye_L','Eye_R','Muzzle','Nose_mouth']:
 m=trimesh.load(io.BytesIO(z.read(n+'.obj')),file_type='obj',process=False); m.apply_translation(next(row['assembly_origin_mm'] for row in json.loads(z.read('Body_validation.json'))['parts'] if row['name']==n)); print(n,m.bounds,flush=True);meshes[n]=m
# ray rasterizer from prior audit, larger hit buffer for body
src=Path('/mnt/data/r1308a/audit.py').read_text();exec(src[src.index('@njit\ndef rays'):src.index('@njit\ndef compare')].replace('24','64').replace('12,2','32,2'))
step=.2; lo=np.array([-33.037,-45.037,54.963]); hi=np.array([33.,31.,114.]); shape=np.ceil((hi-lo)/step).astype(int)+1
@njit
def solid(it,ct,z0,dz,nz):
 nx,ny=ct.shape;out=np.zeros((nx,ny,nz),np.bool_)
 for i in range(nx):
  for j in range(ny):
   for k in range(ct[i,j]):
    a,b=it[i,j,k]; l=max(0,int(np.ceil((a-z0)/dz)));h=min(nz-1,int(np.floor((b-z0)/dz)))
    for q in range(l,h+1):out[i,j,q]=True
 return out
occ={}; odd={}
for k,m in meshes.items():
 if k.startswith('P01'):continue
 a,c=rays(m.triangles,lo,step,*shape[:2]);it,ct,o=intervals(a,c);occ[k]=solid(it,ct,lo[2],step,shape[2]);odd[k]=int(o);del a,c,it,ct;print(k,'voxels',occ[k].sum(),'odd',o,flush=True)
head=np.logical_or.reduce([occ.pop(k) for k in list(occ) if not k.startswith('P01')]);
np.save(P/'head.npy',head);print('head voxels',head.sum(),flush=True)
