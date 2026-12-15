exec(open('audit_magnets.py').read().split('B=body')[0])
report=read('R12C21A_Report.json')
B=body('Body_upper');neighbors={n:body(n) for n in ['Hand_L','Hand_R','Body_lower']}
for i,n in [('P03_01','R12C20A_Pechera.npz'),('P03_02','R12C20B_Espalda.npz'),('P05_01','R12C20D_Correa.npz'),('P05_04','R12C20C_Amarilla.npz'),('P03_03','armadura_original/P03_03.npz'),('P03_04','armadura_original/P03_04.npz')]:neighbors[i]=armor(i,n)
selected=[]
for row in report['rows']:
 if not row['name'].startswith('arm'):continue
 c=np.array(row['center']);n=np.array(row['normal']);r=4.7;v=np.arange(-r,r+.00001,.15);x,y=np.meshgrid(v,v);q=np.c_[x.ravel(),y.ravel()];q=q[np.linalg.norm(q,axis=1)<=r];ang=np.arange(256)*np.pi/128;q=np.vstack([q,np.c_[r*np.cos(ang),r*np.sin(ang)]])
 h=rays(armor(row['part'],'R12C20EF_'+row['part']+'.npz'),c,n,q);bh=rays(B,c,n,q)
 gap=2.3;mouth=2.15;floor=5.;base=5.5
 outer=np.array([a[-1] for a in h]);bo=np.array([a[-1] for a in bh]);
 assert np.isfinite(outer).all()
 ok=np.array([len(a)>=2 and np.count_nonzero(a>base)%2==1 and np.min(abs(a-base))>=.25 for a in h])
 collisions={}
 for ident,mesh in neighbors.items():
  hh=rays(mesh,c,n,q);collision=sum(bool(len(a) and (np.any((a>=mouth)&(a<=base)) or np.count_nonzero(a>mouth)%2==1)) for a in hh);collisions[ident]=collision
 seat=dict(name=row['name'],part=row['part'],center=row['center'],normal=row['normal'],mouth_mm=mouth,floor_mm=floor,base_mm=base,diameter_outer_mm=9.4,diameter_bore_mm=6.2,chamfer_mm=.3,depth_mm=floor-mouth,magnet_thickness_mm=2.7,dry_face_gap_mm=gap,refined_samples=len(q),minimum_body_clearance_mm=float(mouth-bo.max()),minimum_outer_reserve_mm=float(outer.min()-base),base_inside_fraction=float(ok.mean()),neighbor_overlap_rays=collisions)
 seat['pass_screen']=bool(ok.all() and seat['minimum_body_clearance_mm']>=.15 and seat['minimum_outer_reserve_mm']>=.8 and not any(collisions.values()))
 selected.append(seat);print(seat,flush=True)
report['arm_proposed_seats']=selected
(D/'R12C21A_Report.json').write_text(json.dumps(report,indent=2,allow_nan=False))
