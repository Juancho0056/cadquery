from pathlib import Path
import hashlib
D=Path(__file__).resolve().parent
exec((D/'rebuild_R13_01.py').read_text().split('orig=armor')[0])
def get(n):
 with np.load(D/n) as d:return d['vertices'].astype(float),d['faces']
A=get('R13_01E_Pechera.npz');S=get('R13_01E_Base.npz');C=get('R13_01D_Pechera.npz');m=trimesh.Trimesh(*A,process=False);ms=trimesh.Trimesh(*S,process=False);mc=trimesh.Trimesh(*C,process=False)
assert m.is_watertight and m.is_winding_consistent and m.volume>0 and len(m.split(only_watertight=False))==1 and m.area_faces.min()>1e-12
N=len(S[0])//2;sf=S[1][np.all(S[1]<N,axis=1)];e=np.vstack([sf[:,[0,1]],sf[:,[1,2]],sf[:,[2,0]]]);_,ix,ct=np.unique(np.sort(e,axis=1),axis=0,return_index=True,return_counts=True);bd=e[ix[ct==1]];delta=S[0][:N]-S[0][N:];paired=np.linalg.norm(delta,axis=1);rim=paired[bd];rimw=[]
for k in [0,1]:
 t=np.diff(S[0][bd+k*N],axis=1)[:,0];t/=np.linalg.norm(t,axis=1)[:,None];dd=delta[bd];rimw.append(np.linalg.norm(dd-np.sum(dd*t[:,None,:],axis=2)[:,:,None]*t[:,None,:],axis=2))
rimw=np.minimum(*rimw);upper=S[0][bd+N][:,:,2].mean(1)>55
B=body('Body_upper');L=body('Body_lower');bl,_=proj(B);ll,_=proj(L);bl=np.minimum(bl,ll);a,b=proj(A);ca,cb=proj(C);valid=np.isfinite(a)&np.isfinite(bl);gap=bl[valid]-b[valid]
seats=[]
for seat in read('R13_01C_Report.json')['seats']:
 c=np.array(seat['center']);n=np.array(seat['normal']);q=grid(3.0);h=rays(A,c,n,q);prior=rays(S,c,n,q);bodyh=rays(B,c,n,q);floor=np.array([x[0] if len(x) else np.nan for x in h]);out=np.array([x[-1] if len(x) else np.nan for x in h]);bodyout=np.array([x[-1] if len(x) else np.nan for x in bodyh]);outerprev=np.array([x[-1] if len(x) else np.nan for x in prior]);err=np.max(abs(floor-seat['floor_mm']));res=np.min(out-floor);assert all(len(x)==2 for x in h) and err<.035 and res>1.2
 q2=grid(4.7);bh=rays(B,c,n,q2);maxbody=max(max(x) for x in bh if len(x));row=dict(seat,floor_max_error_mm=float(err),minimum_actual_axial_floor_mm=float(res),outer_change_max_mm=float(np.max(abs(out-outerprev))),ray_count=len(q),body_clearance_at_boss_mouth_mm=float(seat['mouth_mm']-maxbody),pass_integrated=True);seats.append(row);print(row['name'],err,res,row['outer_change_max_mm'],row['body_clearance_at_boss_mouth_mm'],flush=True)
results={}
for ident,file in [('P01_01','R12C19J4_Casco.npz'),('P01_02','R12C19J3_Mascara.npz'),('P05_01','R12C20D_Correa.npz'),('P06_05','R12C20EF_P06_05.npz'),('P06_06','R12C20EF_P06_06.npz')]:
 c,e=proj(armor(ident,file));it=np.minimum(b,e)-np.maximum(a,c);results[ident]=dict(overlap_samples=int(np.sum(it>0)),max_projected_overlap_mm=float(max(0,np.max(it))))
ori=[]
for angle in range(-90,181,15):
 r=np.deg2rad(angle);up=np.array([0,np.sin(r),np.cos(r)]);dots=m.face_normals@up;z=A[0]@up;contact=(z[A[1]].max(1)<=z.min()+.2);ori.append(dict(tilt_x_deg=angle,downward_area_mm2=float(m.area_faces[dots<-np.sqrt(.5)].sum()),near_bed_area_mm2=float(m.area_faces[contact].sum()),height_mm=float(np.ptp(z))))
report=dict(revision='R13.01E',source='R13.01D',geometry_sha256=hashlib.sha256((D/'R13_01E_Pechera.npz').read_bytes()).hexdigest(),mesh=dict(vertices=len(m.vertices),triangles=len(m.faces),watertight=bool(m.is_watertight),winding_consistent=bool(m.is_winding_consistent),components=1,volume_mm3=float(m.volume),min_triangle_area_mm2=float(m.area_faces.min())),shell=dict(volume_mm3=float(ms.volume),previous_final_volume_mm3=float(mc.volume),paired_normal_offset_min_mm=float(paired.min()),rim_paired_min_mm=float(rim.min()),rim_perpendicular_edge_tangent_min_mm=float(rimw.min()),upper_rim_perpendicular_edge_tangent_min_mm=float(rimw[upper].min()),rim_segments=len(bd),note='Paired vertices of pre-Boolean shell; not certified global minimum wall thickness'),body_gap=dict(samples=len(gap),median_mm=float(np.median(gap)),min_mm=float(gap.min()),negative=int(np.sum(gap<0)),method='y-axis projection; side gaps are not normal distance'),seats=seats,neighbors=results,orientation_screen=ori,boolean_engine='OpenSCAD 2021.01 CGAL; simple solid; imported mesh independently checked',manufacturing_release=False,blender_runtime='NOT_RUN; final seats integrated offline, no runtime Boolean for chest',limitations=['No global wall thickness or exact collision / mounting trajectory certification','No Bambu Studio or physical print','Small interior indentation from D clearance envelope retained; independent panel sources do not auto-update fused output'])
(D/'R13_01E_Report.json').write_text(json.dumps(report,indent=2,allow_nan=False));print(json.dumps({k:report[k] for k in ['mesh','shell','body_gap','neighbors']},indent=2),flush=True)
