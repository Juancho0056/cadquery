from pathlib import Path
import numpy as np,json,trimesh
D=Path(__file__).resolve().parent
exec((D/'audit_magnets.py').read_text().split('B=body')[0])
with np.load(D/'R13_01_Pechera.npz') as d:A=(d['vertices'].astype(float),d['faces'])
B=body('Body_upper');seats=[]
for s in read('R12C21B_Report.json')['chest_proposed_seats']:
 c=np.array(s['center']);n=np.array(s['normal']);q=grid(4.7);rad=np.linalg.norm(q,axis=1);h=rays(A,c,n,q);bh=rays(B,c,n,q);inn=np.array([a[0] if len(a) else np.nan for a in h]);out=np.array([a[-1] if len(a) else np.nan for a in h]);bo=np.array([a[-1] if len(a) else np.nan for a in bh]);bore=rad<=3.4;print(s['name'],'inner',np.nanmin(inn),np.nanmax(inn),'outer bore',np.nanmin(out[bore]),'outer all',np.nanmin(out),'body',np.nanmax(bo),flush=True)
 for t in [2.7,2.0,1.5,1.0]:
  gap=2.2;mouth=gap-.15;floor=gap+t;base=max(floor+.35,np.nanmax(inn)+.25);clear=mouth-np.nanmax(bo);reserve=np.nanmin(out[bore])-floor;rest=np.nanmin(out)-base;print(t,base,clear,reserve,rest,flush=True)
 seats.append(dict(name=s['name'],part='P03_01',center=s['center'],normal=s['normal'],mouth_mm=2.05,floor_mm=4.9,base_mm=5.25,diameter_outer_mm=9.4,diameter_bore_mm=6.2,chamfer_mm=.3,depth_mm=2.85,magnet_thickness_mm=2.7,dry_face_gap_mm=2.2,minimum_body_clearance_mm=float(2.05-np.nanmax(bo)),minimum_outer_reserve_mm=float(np.nanmin(out[bore])-4.9),minimum_base_outer_reserve_mm=float(np.nanmin(out)-5.25),max_inner_mm=float(np.nanmax(inn)),samples=len(q),all_rays_two=bool(all(len(a)==2 for a in h))))
(D/'R13_01_seats.json').write_text(json.dumps(seats,indent=2))
