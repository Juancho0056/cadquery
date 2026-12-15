import numpy as np, json, trimesh
from pathlib import Path
from scipy.ndimage import map_coordinates, distance_transform_edt
from numba import njit
P=Path(__file__).parent; g=np.load(P/'grid.npz');lo=g['lo'];step=float(g['step']);shape=g['shape'];head=np.load(P/'head.npy')
src=Path('/mnt/data/r1308a/audit.py').read_text();exec(src[src.index('@njit\ndef rays'):src.index('@njit\ndef compare')]);exec(Path(__file__).with_name('fit.py').read_text().split('@njit\ndef solid')[1].split('occ={}',1)[0].join(['@njit\ndef solid','']))
occ=[];sdf=[];meshes=[]
for n in ['helmet_world','mask_world']:
 d=np.load(P/(n+'.npz'));m=trimesh.Trimesh(d['vertices'],d['faces'],process=False);meshes.append(m);a,c=rays(m.triangles,lo,step,*shape[:2]);it,ct,odd=intervals(a,c);o=solid(it,ct,lo[2],step,shape[2]);occ.append(o);del a,c,it,ct;dd=(distance_transform_edt(~o,sampling=step)-distance_transform_edt(o,sampling=step)).astype(np.float32);dd-=np.sign(dd)*step*.5;sdf.append(dd);print(n,odd,flush=True)
hd=(distance_transform_edt(~head,sampling=step)-distance_transform_edt(head,sampling=step)).astype(np.float32);hd-=np.sign(hd)*step*.5
# envelope: fill each row between front/back, left/right, bottom/top; intersection. Conservative about external protrusion.
u=occ[0]|occ[1];env=np.ones_like(u)
for ax in range(3):env &= np.maximum.accumulate(u,axis=ax)&np.flip(np.maximum.accumulate(np.flip(u,axis=ax),axis=ax),axis=ax)
# pad by 0.4 mm as screening tolerance
ed=distance_transform_edt(~env,sampling=step).astype(np.float32);del env,u

def sample(field,p):return map_coordinates(field,((p-lo)/step).reshape(-1,3).T,order=1,mode='constant',cval=100,prefilter=False).reshape(p.shape[:-1])
# sample near seam on mask, right side. A candidate may be shifted locally up to 1.5 mm.
rng=np.random.default_rng(1308);v=meshes[1].vertices;d=sample(sdf[0],v);near=v[(d<1.4)&(v[:,0]>12)&(v[:,2]>74)&(v[:,2]<105)]; print('near',len(near),flush=True)
# cylindrical pads: radius 4.9 (3.1 +1.8), total 4.75 (depth + backing)
x,y=np.meshgrid(np.linspace(-4.9,4.9,11),np.linspace(-4.9,4.9,11));uv=np.stack([x.ravel(),y.ravel()],axis=1);uv=uv[np.linalg.norm(uv,axis=1)<=4.9];q=np.array([[i,j,k] for i,j in uv for k in [.1,1.2,2.4,3.55,4.75]]);qneg=q.copy();qneg[:,2]*=-1
results=[];N=4800
for batch in range(0,N,48):
 centers=near[rng.integers(len(near),size=48)]+rng.uniform(-1.5,1.5,(48,3));normals=rng.normal(size=(48,3));normals/=np.linalg.norm(normals,axis=1)[:,None];ref=np.tile([0.,0.,1.],(48,1));ref[np.abs(normals[:,2])>.9]=[1,0,0];e1=np.cross(normals,ref);e1/=np.linalg.norm(e1,axis=1)[:,None];e2=np.cross(normals,e1);basis=np.stack([e1,e2,normals],axis=1)
 a=centers[:,None,:]+np.einsum('ij,bjk->bik',qneg,basis);b=centers[:,None,:]+np.einsum('ij,bjk->bik',q,basis)
 aa=sample(sdf[0],a);ab=sample(sdf[1],a);ba=sample(sdf[0],b);bb=sample(sdf[1],b);ha=sample(hd,a);hb=sample(hd,b);ea=sample(ed,a);eb=sample(ed,b)
 hostA=(aa<-.1).mean(1);hostB=(bb<-.1).mean(1);cross=((ab<-.1).sum(1)+(ba<-.1).sum(1))/(2*len(q));hc=((ha<.2).sum(1)+(hb<.2).sum(1))/(2*len(q));ext=((ea>.4).sum(1)+(eb>.4).sum(1))/(2*len(q));score=np.minimum(hostA,hostB)-3*cross-4*hc-2*ext
 for i in range(48):results.append({'center':centers[i].tolist(),'axis':normals[i].tolist(),'hostA':float(hostA[i]),'hostB':float(hostB[i]),'cross':float(cross[i]),'head':float(hc[i]),'external':float(ext[i]),'score':float(score[i])})
results.sort(key=lambda a:a['score'],reverse=True);valid=[a for a in results if a['hostA']>=.10 and a['hostB']>=.10 and a['cross']==0 and a['head']==0 and a['external']==0];report={'method':'randomized coarse screening of two opposed cylindrical reinforcement envelopes, each r4.9 x 4.75 mm, 0.2mm mouth gap; corrected meshes; right seam only; not proof of feasibility or impossibility','evaluated':N,'points_per_pad':len(q),'criteria':{'host_fraction_each_min':.10,'cross_fraction_max':0,'head_clearance_mm':.2,'external_envelope_tolerance_mm':.4},'valid':len(valid),'top_20':results[:20]};(P/'R13_08B_Asientos_Cribado.json').write_text(json.dumps(report,indent=2));print('valid',len(valid),'best',results[0],flush=True)
