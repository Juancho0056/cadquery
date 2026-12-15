import numpy as np, scipy.sparse as sp, vtk, zipfile, json, io, hashlib, sys
from pathlib import Path
from scipy.sparse.csgraph import connected_components
from vtk.util.numpy_support import numpy_to_vtk, numpy_to_vtkIdTypeArray, vtk_to_numpy

def topo(v,f):
 c=np.arange(f.size).reshape(f.shape); u=f.ravel(); w=f[:,[1,2,0]].ravel(); a=c.ravel(); b=c[:,[1,2,0]].ravel(); lo=np.minimum(u,w); hi=np.maximum(u,w); ix=np.lexsort((hi,lo)); keys=np.c_[lo[ix],hi[ix]]; start=np.r_[0,1+np.flatnonzero(np.any(keys[1:]!=keys[:-1],axis=1))]; counts=np.diff(np.r_[start,len(ix)]); t=dict(boundary=int((counts==1).sum()),nonmanifold=int((counts>2).sum()),euler=int(len(v)-len(counts)+len(f)))
 if np.any(counts!=2):return t
 low=np.where(u<w,a,b)[ix];high=np.where(u<w,b,a)[ix];x=np.r_[low[::2],high[::2]];y=np.r_[low[1::2],high[1::2]];k,lab=connected_components(sp.coo_matrix((np.ones(len(x),np.uint8),(x,y)),shape=(f.size,f.size)).tocsr(),directed=False);first=np.full(k,f.size);np.minimum.at(first,lab,np.arange(f.size));fans=np.bincount(u[first],minlength=len(v));p=ix.reshape(-1,2)//3; shells=connected_components(sp.coo_matrix((np.ones(len(p),np.uint8),(p[:,0],p[:,1])),shape=(len(f),len(f))).tocsr(),directed=False,return_labels=False)
 t.update(singular=int((fans>1).sum()),unused=int((fans==0).sum()),same_direction=int((u[ix[::2]]==u[ix[1::2]]).sum()),shells=int(shells),zero_area=int((np.linalg.norm(np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]),axis=1)==0).sum()));return t

def mesh(v,f):
 p=vtk.vtkPoints();p.SetData(numpy_to_vtk(np.ascontiguousarray(v),deep=True));c=vtk.vtkCellArray();c.SetData(numpy_to_vtkIdTypeArray(np.arange(0,3*(len(f)+1),3,dtype=np.int64),deep=True),numpy_to_vtkIdTypeArray(f.astype(np.int64).ravel(),deep=True));m=vtk.vtkPolyData();m.SetPoints(p);m.SetPolys(c);return m

def points(v,f):
 r=np.random.default_rng(1512);t=v[f[r.choice(len(f),min(12000,len(f)),replace=False)]];return np.concatenate([v,t.mean(axis=1),(t[:,0]+t[:,1])/2])
def distances(a,b,centers):
 loc=vtk.vtkStaticCellLocator();loc.SetDataSet(b);loc.BuildLocator();p=[0.,0.,0.];cell=vtk.reference(0);sub=vtk.reference(0);d=vtk.reference(0.);out=np.empty(len(a))
 for i,x in enumerate(a):loc.FindClosestPoint(x,p,cell,sub,d);out[i]=float(d)**.5
 regions=[]
 for center in centers:
  mask=np.linalg.norm(a-center,axis=1)<=6;regions.append({'center':list(center),'samples':int(mask.sum()),'max_mm':float(out[mask].max()) if mask.any() else None})
 return {'samples':len(a),'max_mm':float(out.max()),'regions':regions}
def vol(v,f):
 a,b,c=v.astype(float)[f].transpose(1,0,2);return float(np.einsum('ij,ij->i',a,np.cross(b,c)).sum()/6)
def screen(archive,output,role,side):
 output.mkdir(parents=True,exist_ok=True)
 with zipfile.ZipFile(archive) as z:
  m={(r['role'],r['side']):r for r in json.loads(z.read('R13_04M_Informe_superficies.json'))};p={r['side']:r for r in json.loads(z.read('R13_04P_Informe.json'))};j={r['file']:r for r in json.loads(z.read('R13_04J_new_seats.json'))}
  s=-1 if side=='L' else 1;name=f'R13_04R_{role}_{side}.npz' if role in ('Hombrera','Antebrazo') else m[role,side]['file'];raw=z.read(name)
  with np.load(io.BytesIO(raw),allow_pickle=False) as a:v=a['vertices'].astype(np.float64);f=a['faces'].astype(np.int32)
  if role=='Antebrazo':
   with np.load(io.BytesIO(z.read('R13_04S_Antebrazo_R.npz')),allow_pickle=False) as a:
    if not np.array_equal(v*[-1,1,1],a['vertices']) or not np.array_equal(f[:,[0,2,1]],a['faces']):raise ValueError('Mirror mismatch')
  if role=='Hombrera':centers=[p[side]['internal_mouth'],p[side]['accessory_mouth']]
  elif role in ('Union','Antebrazo'):centers=[r['center'] for r in j[m[role,side]['source']]['seats']]
  else:centers=[]
  if role in ('Mano','Antebrazo'):centers.append([s*49,0,25])
 old=topo(v,f);row={'role':role,'side':side,'source':name,'source_sha256':hashlib.sha256(raw).hexdigest(),'faces':len(f),'source_bytes':len(raw),'topology':old,'attempts':[]};original=mesh(v,f);sample=points(v,f);volume=vol(v,f)
 for reduction in (.8,.6,.4):
  d=vtk.vtkQuadricDecimation();d.SetInputData(original);d.SetTargetReduction(reduction);d.VolumePreservationOn();d.Update();o=d.GetOutput();w=vtk_to_numpy(o.GetPoints().GetData()).astype(np.float32);g=vtk_to_numpy(o.GetPolys().GetConnectivityArray()).reshape(-1,3).astype(np.int32);t=topo(w,g);r={'reduction':reduction,'faces':len(g),'topology':t,'pass':False};row['attempts'].append(r)
  if t!=old or any(t.get(k,1) for k in ('boundary','nonmanifold','singular','unused','same_direction','zero_area')):continue
  a=distances(sample,mesh(w,g),centers);b=distances(points(w,g),original,centers);dv=100*(vol(w,g)-volume)/abs(volume);r.update(forward=a,reverse=b,volume_delta_pct=dv)
  if max(a['max_mm'],b['max_mm'])>.05 or abs(dv)>.5 or any(x['max_mm'] is None or x['max_mm']>.02 for x in a['regions']+b['regions']):continue
  dest=output/(role+'_'+side+'.npz');np.savez_compressed(dest,vertices=w,faces=g);r.update({'pass':True,'bytes':dest.stat().st_size,'sha256':hashlib.sha256(dest.read_bytes()).hexdigest()});break
 (output/(role+'_'+side+'.json')).write_text(json.dumps(row,indent=2));print(role,side,[(r['reduction'],r['faces'],r['pass']) for r in row['attempts']],flush=True)
if __name__=='__main__':
 archive,output=map(Path,sys.argv[1:3]);role,side=sys.argv[3:5]
 if (role,side) not in {(r,s) for r in ('Hombrera','Union','Mano') for s in ('L','R')}|{('Antebrazo','L')}:raise ValueError('Invalid part; right forearm derives from left')
 with archive.open('rb') as stream:
  if hashlib.file_digest(stream,'sha256').hexdigest()!='518bf062d120dcc9346fc8b3c2c32d5e3305f07a2924cdd7464f375dc94d771c':raise ValueError('Wrong archive')
 screen(archive,output,role,side)
