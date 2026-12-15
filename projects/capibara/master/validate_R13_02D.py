from pathlib import Path
import hashlib, json, numpy as np, trimesh
from scipy.spatial.transform import Rotation
from shapely.geometry import Polygon
from shapely.ops import unary_union
D=Path(__file__).resolve().parent
exec((D/'rebuild_R13_01.py').read_text().split('orig=armor')[0])
path=D/'R13_02D_Pechera.npz'; report=read('R13_02D_Report.json'); assert hashlib.sha256(path.read_bytes()).hexdigest()==report['geometry_sha256']
with np.load(path) as d: v=d['vertices'].astype(float);f=d['faces']
m=trimesh.Trimesh(v,f,process=False); A=(v,f); B=body('Body_upper'); L=body('Body_lower');a,b=proj(A);bl=np.minimum(proj(B)[0],proj(L)[0]);valid=np.isfinite(a)&np.isfinite(bl);gap=bl[valid]-b[valid]
print('gap',len(gap),np.percentile(gap,[0,5,25,50,75,95,100]),flush=True)
neighbors={}
for ident,file in [('P01_01','R12C19J4_Casco.npz'),('P01_02','R12C19J3_Mascara.npz'),('P05_01','R12C20D_Correa.npz'),('P06_05','R12C20EF_P06_05.npz'),('P06_06','R12C20EF_P06_06.npz')]:
 c,e=proj(armor(ident,file));it=np.minimum(b,e)-np.maximum(a,c);neighbors[ident]=int(np.sum(it>0))
print('neighbors',neighbors,flush=True)
seats=[]; seatmaps=[]
for seat in report['seats']:
 c=np.asarray(seat['center']);n=np.asarray(seat['normal']);q=grid(3.0);h=rays(A,c,n,q);h=[x[np.r_[True,np.diff(x)>0.00015]] if len(x) else x for x in h];floor=np.array([x[0] for x in h]);reserve=np.array([x[1]-x[0] for x in h]);count=np.array([len(x) for x in h]);extra=[np.diff(x)[1:] for x in h if len(x)>2];bh=rays(B,c,n,grid(4.7));bodyclear=seat['mouth_mm']-max(x[-1] for x in bh if len(x));row=dict(name=seat['name'],ray_count=len(q),floor_max_error_mm=float(np.max(abs(floor-seat['floor_mm']))),floor_reserve_min_mm=float(reserve.min()),mouth_body_clearance_mm=float(bodyclear),extra_crossing_rays=int(sum(count>2)),odd_crossing_rays=int(sum(count%2)),extra_crossing_interval_min_mm=float(min(x.min() for x in extra)),extra_crossing_interval_max_mm=float(max(x.max() for x in extra)),nominal_gap_mm=seat['dry_face_gap_mm'],magnet_axial_intrusion_samples=int(sum(floor<seat['floor_mm']-.005)))
 seats.append(row);seatmaps.append((q,count,reserve));print(row,flush=True)
def clip_tri(t,z):
 out=[]
 for i in range(3):
  p=t[i-1];q=t[i];ip=p[2]<=z;iq=q[2]<=z
  if ip!=iq:out.append(p+(q-p)*((z-p[2])/(q[2]-p[2])))
  if iq:out.append(q)
 return np.array(out)
ori=[]
for angle in range(-90,181,5):
 R=Rotation.from_euler('x',angle,degrees=True).as_matrix();w=v@R.T;w[:,2]-=w[:,2].min();tr=w[f];down=(m.face_normals@R.T)[:,2]<-np.sqrt(.5);near=tr[:,:,2].min(1)<.2;polys=[]
 for t in tr[near]:
  p=clip_tri(t,.2)
  if len(p)>=3:
   pp=Polygon(p[:,:2]);
   if pp.is_valid and pp.area>1e-12:polys.append(pp)
 area=unary_union(polys).area if polys else 0
 ori.append(dict(tilt_x_deg=angle,downward_area_mm2=float(m.area_faces[down].sum()),projected_bottom_0_2_mm2=float(area),height_mm=float(np.ptp(w[:,2]))))
print('best down',sorted(ori,key=lambda x:x['downward_area_mm2'])[:8],flush=True);print('best support',sorted(ori,key=lambda x:-x['projected_bottom_0_2_mm2'])[:8],flush=True)
res=dict(revision='R13.02D-V1',geometry_unchanged=True,geometry_sha256=report['geometry_sha256'],mesh=report['mesh'],body_gap=dict(samples=len(gap),min_mm=float(gap.min()),median_mm=float(np.median(gap)),p95_mm=float(np.percentile(gap,95)),negative=int(sum(gap<0)),method='axial projection along Y, grid 0.2mm, not normal clearance'),neighbors_projected_overlap_samples=neighbors,seats=seats,orientation=ori,manufacturing_release=False,limitations=['No exact 3D interference or mounting trajectory test','Extra crossing rays remain; no global self-intersection certificate','Orientation metrics are geometric screening only, not slice result','No Blender/Bambu Studio runtime or physical testing'])
(D/'R13_02D_Validacion.json').write_text(json.dumps(res,indent=2))
import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
fig,ax=plt.subplots(1,3,figsize=(13,4),layout='constrained');G=np.full_like(a,np.nan);G[valid]=gap
im=ax[0].imshow(G,origin='lower',extent=[xs[0],xs[-1],zs[0],zs[-1]],vmin=0,vmax=4,cmap='viridis');ax[0].set_title('Holgura axial al cuerpo (mm)');ax[0].set_xlabel('X (mm)');ax[0].set_ylabel('Z (mm)');fig.colorbar(im,ax=ax[0],shrink=.7)
for i,(q,count,reserve) in enumerate(seatmaps):
 ax[i+1].scatter(q[:,0],q[:,1],c=np.where(count>2,'#c13e26','#367eaa'),s=9);ax[i+1].set_aspect('equal');ax[i+1].set_title(seats[i]['name']+f' — {sum(count>2)} rayos extra');ax[i+1].set_xlabel('u (mm)');ax[i+1].set_ylabel('v (mm)')
fig.suptitle('R13.02D — rojo = rayos con más de dos cruces');fig.savefig(D/'R13_02D_Validacion.png',dpi=170);plt.close(fig)
