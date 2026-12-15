from pathlib import Path
import hashlib
D=Path(__file__).resolve().parent
exec((D/'rebuild_R13_01.py').read_text().split('orig=armor')[0])
oldreport=read('R13_01B_Report.json')
B=body('Body_upper');L=body('Body_lower');bl,_=proj(B);ll,_=proj(L);bl=np.minimum(bl,ll)
def get(n):
 d=np.load(D/n);return d['vertices'].astype(float),d['faces']
A=get('R13_01C_Pechera.npz');old=get('R13_01B_Pechera.npz');a,b=proj(A);oa,ob=proj(old);valid=np.isfinite(a)&np.isfinite(bl);gap=bl[valid]-b[valid];m=trimesh.Trimesh(*A,process=False)
N=len(A[0])//2;sheet=int(np.sum(np.all(A[1]<N,axis=1)))
def gauge(a,b):
 mask=np.isfinite(a)&np.isfinite(b);gz,gx=np.gradient(fill(b),step);vals=(b[mask]-a[mask])/np.sqrt(1+gx[mask]**2+gz[mask]**2);return dict(samples=len(vals),percentiles_mm=np.percentile(vals,[0,1,5,50,95,100]).tolist(),below_1_6=int(np.sum(vals<1.6)),method='local tangent-plane approximation on reprojected mesh, 0.2 mm grid; not global wall thickness')
g0=gauge(oa,ob);g1=gauge(a,b);print('gauge',g0,g1,flush=True)
seats=[]
for s in oldreport['seats']:
 c=np.array(s['center']);n=np.array(s['normal']);q=grid(4.7);rad=np.linalg.norm(q,axis=1);h=rays(A,c,n,q);bh=rays(B,c,n,q);inn=np.array([a[0] if len(a) else np.nan for a in h]);out=np.array([a[-1] if len(a) else np.nan for a in h]);bo=np.array([a[-1] if len(a) else np.nan for a in bh]);bore=rad<=3.4
 x=dict(s,minimum_body_clearance_mm=float(s['mouth_mm']-np.nanmax(bo)),minimum_outer_reserve_mm=float(np.nanmin(out[bore])-s['floor_mm']),minimum_base_outer_reserve_mm=float(np.nanmin(out)-s['base_mm']),max_inner_mm=float(np.nanmax(inn)),samples=len(q),all_rays_two=bool(all(len(a)==2 for a in h)))
 x['pass_screen']=bool(x['all_rays_two'] and np.isfinite(bo).all() and x['minimum_body_clearance_mm']>=.15 and x['minimum_outer_reserve_mm']>=1.2 and x['minimum_base_outer_reserve_mm']>=.3 and x['max_inner_mm']<s['base_mm']-.25);seats.append(x);print('seat',x['name'],x['pass_screen'],x['minimum_outer_reserve_mm'],flush=True)
results={}
for ident,file in [('P01_01','R12C19J4_Casco.npz'),('P01_02','R12C19J3_Mascara.npz'),('P05_01','R12C20D_Correa.npz'),('P06_05','R12C20EF_P06_05.npz'),('P06_06','R12C20EF_P06_06.npz')]:
 c,e=proj(armor(ident,file));inter=np.minimum(b,e)-np.maximum(a,c);before=np.minimum(ob,e)-np.maximum(oa,c);r={'overlap_samples_new':int(np.sum(inter>0)),'max_projected_overlap_mm':float(max(0,np.max(inter))),'overlap_samples_before':int(np.sum(before>0)),'max_before_mm':float(max(0,np.max(before)))};results[ident]=r;print(ident,r,flush=True)
ori=[]
for angle in range(-90,181,15):
 r=np.deg2rad(angle);up=np.array([0,np.sin(r),np.cos(r)]);dots=m.face_normals@up;z=A[0]@up;contact=(z[A[1]].max(1)<=z.min()+.2);ori.append(dict(tilt_x_deg=angle,up=up.tolist(),downward_area_mm2=float(m.area_faces[dots<-np.sqrt(.5)].sum()),near_bed_area_mm2=float(m.area_faces[contact].sum()),height_mm=float(np.ptp(z))))
print('orient', sorted(ori,key=lambda x:x['downward_area_mm2'])[:5],flush=True)
report=dict(revision='R13.01C',source='R13.01B',geometry_sha256=hashlib.sha256((D/'R13_01C_Pechera.npz').read_bytes()).hexdigest(),mesh=dict(vertices=len(m.vertices),triangles=len(m.faces),triangles_per_sheet=sheet,watertight=bool(m.is_watertight),winding_consistent=bool(m.is_winding_consistent),components=len(m.split(only_watertight=False)),volume_mm3_before_boolean=float(m.volume),min_triangle_area_mm2=float(m.area_faces.min())),body_gap=dict(samples=len(gap),median_mm=float(np.median(gap)),min_mm=float(gap.min()),negative=int(np.sum(gap<0)),method='y axial projection, 0.2 mm'),normal_gauge_before=g0,normal_gauge_after=g1,seats=seats,neighbors=results,orientation_screen=ori,manufacturing_release=False,blender_runtime='NOT_RUN; runtime Boolean guard',limitations=['No full 3D collision / global wall thickness / self-intersection certification','Orientation screen before booleans; no slicer or physical print','Body controls neutral','Existing 6 x 2.7 magnets retained'])
(D/'R13_01C_Report.json').write_text(json.dumps(report,indent=2,allow_nan=False))
