from pathlib import Path
import json,numpy as np
D=Path(__file__).resolve().parent
exec((D/'audit_magnets.py').read_text().split('B=body')[0])
def mesh(fn):
 with np.load(D/fn) as d:return d['vertices'].astype(float),d['faces']
def clean(h):return [x[np.r_[True,np.diff(x)>0.00015]] if len(x) else x for x in h]
B=body('Body_upper');Y=armor('P05_04','R12C20C_Amarilla.npz');belt=mesh('Correa_ensamblaje.npz')
A={'P03_01':mesh('R13_02D_Pechera.npz'),'P06_05':mesh('Brazal_L_ensamblaje.npz'),'P06_06':mesh('Brazal_R_ensamblaje.npz'),'P05_04':Y}
body_seats={s['name']:s for s in read('R12C14_Report.json')['seats']+read('R12C17B_Report.json')['seats']}
rows=[]
for s in read('R13_02D_Report.json')['seats']+read('R12C21A_Report.json')['arm_proposed_seats']:
 c=np.array(s['center']);n=np.array(s['normal']);q=grid(3.0);bh=clean(rays(B,c,n,q));ah=clean(rays(A[s['part']],c,n,q));
 # Select the intersection closest to the documented floor; front seats are internal.
 b=body_seats[s['name']];bc=np.array(b['center']); expected=(bc-c)@n
 bf=np.array([x[np.argmin(abs(x-expected))] if len(x) else np.nan for x in bh]);af=np.array([x[0] if len(x) else np.nan for x in ah]);
 b=body_seats[s['name']];bc=np.array(b['center']); expected=(bc-c)@n
 lateral=np.linalg.norm((bc-c)-expected*n)
 # Face gap: internal body magnets end at floor; external arm magnets extend 2.7 mm.
 gap=af-bf-2.7-(0 if s['name'].startswith('front') else 2.7)
 row=dict(name=s['name'],rays=len(q),body_floor_expected_mm=float(expected),body_floor_min_max_mm=[float(np.nanmin(bf)),float(np.nanmax(bf))],armor_floor_expected_mm=s['floor_mm'],armor_floor_min_max_mm=[float(np.nanmin(af)),float(np.nanmax(af))],axis_offset_mm=float(lateral),magnet_face_gap_mm=[float(np.nanmin(gap)),float(np.nanmax(gap))],magnet_overlap_samples=int(np.sum(gap<-.02)),body_hits=int(np.isfinite(bf).sum()),armor_hits=int(np.isfinite(af).sum()),body_installation="internal; magnet face at floor" if s['name'].startswith('front') else "external; magnet face 2.7 mm beyond floor",armor_center=c.tolist(),body_floor_center=bc.tolist(),normal=n.tolist())
 rows.append(row);print(row,flush=True)
s=body_seats['back_lower'];c=np.array(s['center']);n=np.array(s['normal']);q=grid(3.0);h=clean(rays(Y,c,n,q));print('yellow',sum(len(x)>0 for x in h),len(q),len(h[np.argmin(np.linalg.norm(q,axis=1))]),flush=True)
# exact full surface projected intervals along Y over yellow footprint: compare disjoint solid intervals, skip odd crossings.
lo=Y[0].min(0);hi=Y[0].max(0);xx,zz=np.meshgrid(np.arange(lo[0],hi[0]+.001,.2),np.arange(lo[2],hi[2]+.001,.2));q=np.c_[xx.ravel(),-zz.ravel()];c=np.zeros(3);n=np.array([0,1.,0]);yh=clean(rays(Y,c,n,q));ch=clean(rays(belt,c,n,q));overlap=[];distance=[];odd=0
for a,b in zip(yh,ch):
 if len(a)%2 or len(b)%2:odd+=1;continue
 if not len(a) or not len(b):continue
 for a0,a1 in zip(a[::2],a[1::2]):
  for b0,b1 in zip(b[::2],b[1::2]):
   signed=max(a0,b0)-min(a1,b1);distance.append(signed)
   if signed<-.02:overlap.append(-signed)
print('yellow-belt',len(distance),len(overlap),max(overlap,default=0),min(distance,default=None),odd,flush=True)
from scipy.spatial import cKDTree
dist,idx=cKDTree(belt[0]).query(Y[0]); print('yellow belt vertex upper bound',dist.min(),flush=True)
report={'revision':'R13.06C','status':'audit only, no mesh modification','magnetic':rows,'yellow_current_body_axis':{'disk_rays':len(h),'hits':sum(len(x)>0 for x in h),'center_ray_hits':len(h[np.argmin(np.linalg.norm(grid(3.0),axis=1))])},'yellow_belt_Y_projection':{'nearest_vertex_pair_mm_upper_bound':float(dist.min()),'grid_step_mm':.2,'interval_pairs':len(distance),'overlap_pairs_gt_0_02mm':len(overlap),'max_overlap_mm':max(overlap,default=0),'min_signed_gap_mm':min(distance,default=None),'skipped_odd_rays':odd},'limitations':['Neutral pose static meshes, sampled axial ray checks; not full collision detection.','Back R13.03A absent; yellow geometry reference, not printable.','No Blender or physical test.']}
s=body_seats['back_lower']; y=read('R12C20C_Report.json')['magnetic']; c=np.array(s['center']); n=np.array(s['normal']); p=np.array(y['hypothetical_yellow_face_mm']); yn=np.array(y['candidate_axis']); d=p-c; ax=d@n
report['yellow_current_body_axis'].update({'hypothetical_yellow_face_center_mm':p.tolist(),'body_active_face_center_mm':c.tolist(),'hypothetical_lateral_offset_mm':float(np.linalg.norm(d-ax*n)),'hypothetical_axial_offset_mm':float(ax),'hypothetical_axis_angle_deg':float(np.degrees(np.arccos(np.clip(n@yn,-1,1)))),'warning':'Comparison to hypothetical disk face from R12C20C, not measured actual socket; existing cavity deformed.'})
(D/'R13_06C_Auditoria.json').write_text(json.dumps(report,indent=2))
