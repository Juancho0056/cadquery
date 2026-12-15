from pathlib import Path
import numpy as np,json
D=Path(__file__).resolve().parent
def read(n):return json.loads((D/n).read_text())
p=read('R12C19F_Poses.json')['poses'];p['P03_02']['t']=(np.array(p['P03_02']['t'])+read('R12C19G_Report.json')['back_translation_mm']).tolist()
for n in ['H','H1','I','J','J1','J5']:p.update(read('R12C19'+n+'_Poses.json')['poses'])
def armor(i,n):
 with np.load(D/n) as d:v=d['vertices'].astype(float);f=d['faces']
 return v@np.array(p[i]['R']).T+np.array(p[i]['t']),f
def body(n):
 v=[];f=[]
 for l in (D/(n+'.obj')).open():
  if l.startswith('v '):v.append(list(map(float,l.split()[1:4])))
  if l.startswith('f '):
   a=[int(x.split('/')[0])-1 for x in l.split()[1:]];f.extend([[a[0],a[j],a[j+1]] for j in range(1,len(a)-1)])
 o=next(x['assembly_origin_mm'] for x in read('Body_validation.json')['parts'] if x['name']==n)
 return np.array(v)+o,np.array(f)
def frame(n):
 n=np.array(n,dtype=float);n/=np.linalg.norm(n);u=np.array([1.,0,0]);u-=n*(u@n);u/=np.linalg.norm(u);return np.column_stack([u,np.cross(n,u),n])
def rays(mesh,c,n,q):
 v,f=mesh;v=(v-c)@frame(n);t=v[f];lo=t[:,:,:2].min(1);hi=t[:,:,:2].max(1);sel=np.all((hi>=q.min(0))&(lo<=q.max(0)),axis=1);t=t[sel];lo=lo[sel];hi=hi[sel];hits=[[] for _ in q]
 for a,b,h in zip(t,lo,hi):
  ids=np.flatnonzero(np.all((q>=b-1e-9)&(q<=h+1e-9),axis=1))
  if not len(ids):continue
  e=a[1]-a[0];g=a[2]-a[0];det=e[0]*g[1]-e[1]*g[0]
  if abs(det)<1e-12:continue
  r=q[ids]-a[0,:2];s=(r[:,0]*g[1]-r[:,1]*g[0])/det;w=(e[0]*r[:,1]-e[1]*r[:,0])/det
  ok=(s>=-1e-8)&(w>=-1e-8)&(s+w<=1+1e-8)
  for j,z in zip(ids[ok],(a[0,2]+s*e[2]+w*g[2])[ok]):hits[j].append(float(z))
 return [np.array(sorted(set(round(x,6) for x in h))) for h in hits]
def grid(r):
 a=np.arange(-r,r+.001,.25);x,y=np.meshgrid(a,a);q=np.c_[x.ravel(),y.ravel()];q=q[np.linalg.norm(q,axis=1)<=r+1e-8];ang=np.arange(128)*np.pi/64;return np.vstack([q,np.c_[r*np.cos(ang),r*np.sin(ang)]])
B=body('Body_upper');A={i:armor(i,n) for i,n in [('P03_01','R12C20A_Pechera.npz'),('P03_02','R12C20B_Espalda.npz'),('P05_04','R12C20C_Amarilla.npz'),('P06_05','R12C20EF_P06_05.npz'),('P06_06','R12C20EF_P06_06.npz')]}
rows=[]
for s in read('R12C14_Report.json')['seats']+read('R12C17B_Report.json')['seats']:
 name=s['name'];i={'front':'P03_01','back':'P03_02','back_lower':'P05_04','arm_L':'P06_05','arm_R':'P06_06'}[name if name in ('back_lower','arm_L','arm_R') else name.split('_')[0]];n=np.array(s['normal']);c=np.array(s['center'])+(2.7*n if name.startswith('arm') else 0)
 q=grid(4.7);h=rays(A[i],c,n,q);bh=rays(B,c,n,q);disk=np.linalg.norm(q,axis=1)<=3.0+1e-8
 aa=[x[(x>=0)&(x<=30)] for x in h];bb=[x[(x>=-15)&(x<=12)] for x in bh];inn=np.array([x[0] if len(x) else np.nan for x in aa]);out=np.array([x[-1] if len(x) else np.nan for x in aa]);bo=np.array([x[-1] if len(x) else np.nan for x in bb]);valid=np.isfinite(inn)&np.isfinite(out)
 def stat(x):
  x=x[np.isfinite(x)];return [float(t) for t in [x.min(),np.median(x),x.max()]] if len(x) else None
 row=dict(name=name,part=i,center=c.tolist(),normal=n.tolist(),samples=len(q),armor_hits=int(valid.sum()),disk_samples=int(disk.sum()),disk_hits=int((valid&disk).sum()),armor_inner_mm=stat(inn[disk]),armor_outer_mm=stat(out[disk]),body_outer_mm=stat(bo[disk]),body_to_armor_mm=stat((inn-bo)[disk]),candidates=[])
 if name!='back_lower':
  for r in [4.3,4.5,4.7]:
   ix=np.linalg.norm(q,axis=1)<=r+1e-8
   for gap in [2.0,2.1,2.2,2.3,2.4]:
    mouth=gap-.15;floor=gap+2.7;base=floor+.5
    ok=np.array([len(x)>=2 and np.count_nonzero(x>base)%2==1 and np.min(abs(x-base))>=.25 for x in h])
    clearance=mouth-np.nanmax(bo[ix]);reserve=np.nanmin(out[ix])-base if valid[ix].any() else -999
    row['candidates'].append(dict(radius=r,gap=gap,mouth=mouth,floor=floor,base=base,coverage=float(valid[ix].mean()),base_overlap_fraction=float(ok[ix].mean()),mouth_clearance=float(clearance),outer_reserve=float(reserve),pass_screen=bool(valid[ix].all() and np.isfinite(bo[ix]).all() and ok[ix].all() and clearance>=.15 and reserve>=.8)))
 rows.append(row);print(name,row['disk_hits'],row['disk_samples'],row['armor_inner_mm'],row['body_outer_mm'],row['armor_outer_mm'],[(x['radius'],x['gap']) for x in row['candidates'] if x['pass_screen']],flush=True)
report={'revision':'R12C21A','source':'R12C20EF','method':'parallel rays; sampled footprint; neutral controls; no evaluated G booleans; first/last positive crossings not guaranteed contiguous; candidate base parity screening only','rows':rows,'unresolved':['helmet: no verified body seat in current seven-seat reference','lower body: two channels without confirmed final disk seat/partner','yellow: separate 4mm or steel candidate needs bench test'],'manufacturing_release':False}
(D/'R12C21A_Report.json').write_text(json.dumps(report,indent=2,allow_nan=False))
