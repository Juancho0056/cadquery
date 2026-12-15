import numpy as np, zipfile, hashlib, json, pathlib, re
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
root=pathlib.Path('/mnt/data/R12C19C_Master'); out=root/'armadura_original'
source=pathlib.Path('/mnt/data/iron-capybara20260522-1-cunrxw(1).zip')
rows=[]; plates=[]
dt=np.dtype([('normal','<f4',(3,)),('tri','<f4',(3,3)),('attr','<u2')])
with zipfile.ZipFile(source) as z:
 for name in sorted(n for n in z.namelist() if re.match(r'^\d.*\.stl$',n.split('/')[-1],re.I)):
  plate=int(name.split('/')[-1][0]); raw=z.read(name); nt=int.from_bytes(raw[80:84],'little'); a=np.frombuffer(raw,dtype=dt,offset=84,count=nt)['tri'].copy(); assert len(raw)==84+50*nt
  v,idx=np.unique(a.reshape(-1,3),axis=0,return_inverse=True); f=idx.reshape(-1,3).astype(np.int32); del idx
  graph=coo_matrix((np.ones(len(f)*2,dtype=np.int8),(np.r_[f[:,0],f[:,0]],np.r_[f[:,1],f[:,2]])),shape=(len(v),len(v))).tocsr(); nc,l=connected_components(graph,directed=False); del graph
  fl=l[f[:,0]]; assert np.all(l[f]==fl[:,None]); counts=np.bincount(fl,minlength=nc); order=sorted(np.flatnonzero(counts),key=lambda k:(-counts[k],int(np.flatnonzero(fl==k)[0])))
  check=np.zeros(len(f),bool)
  for j,k in enumerate(order):
   ix=np.flatnonzero(fl==k); fs=f[ix]; ui,inv=np.unique(fs,return_inverse=True); vv=v[ui]; ff=inv.reshape(-1,3).astype(np.int32); assert np.array_equal(vv[ff],a[ix]); check[ix]=True
   key=f'P{plate:02d}_{j+1:02d}'; path=out/(key+'.npz'); np.savez_compressed(path,vertices=vv,faces=ff)
   rows.append(dict(id=key,plate=plate,component=j+1,source=name,vertices=len(vv),triangles=len(ff),min_mm=vv.min(0).tolist(),max_mm=vv.max(0).tolist(),dimensions_mm=np.ptp(vv,axis=0).tolist(),file=path.name,sha256=hashlib.sha256(path.read_bytes()).hexdigest(),geometry_exact=True))
  assert check.all(); plates.append(dict(plate=plate,source=name,triangles=nt,components=len(order),sha256=hashlib.sha256(raw).hexdigest())); print(plate,nt,len(order),flush=True); del raw,a,v,f,l,fl,check
(root/'inventario.json').write_text(json.dumps(dict(source=source.name,plates=plates,components=rows),indent=2))
