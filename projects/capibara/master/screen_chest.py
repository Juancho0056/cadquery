from pathlib import Path
exec(open(Path(__file__).with_name('audit_magnets.py')).read().split('B=body')[0])
B=body('Body_upper'); A=armor('P03_01','R12C20A_Pechera.npz'); report=read('R12C21A_Report.json'); results=[]
for row in report['rows']:
 if not row['name'].startswith('front'):continue
 c=np.array(row['center']);n=np.array(row['normal']);r=4.7;v=np.arange(-r,r+.00001,.15);x,y=np.meshgrid(v,v);q=np.c_[x.ravel(),y.ravel()];q=q[np.linalg.norm(q,axis=1)<=r];ang=np.arange(256)*np.pi/128
 for rr in [3.1,3.4,4.1,4.3,4.5,4.7]:q=np.vstack([q,np.c_[rr*np.cos(ang),rr*np.sin(ang)]])
 h=rays(A,c,n,q);bh=rays(B,c,n,q);bo=np.array([a[-1] if len(a) else np.nan for a in bh]);outer=np.array([a[-1] if len(a) else np.nan for a in h]);rad=np.linalg.norm(q,axis=1)
 for radius in [4.1,4.3,4.5,4.7]:
  ix=rad<=radius+1e-8;bore=rad<=3.4+1e-8
  for base in np.arange(3.4,5.01,.1):
   if base>np.nanmin(outer[ix])-.5:continue
   ok=np.array([len(a)>=2 and np.count_nonzero(a>base)%2==1 and np.min(abs(a-base))>=.15 for a in h])
   if not ok[ix].all():continue
   for gap in [2.,2.1,2.2,2.3,2.4]:
    mouth=gap-.15
    for thick in [.5,.8,1.,1.2,1.5,2.,2.7]:
     floor=gap+thick
     if base<floor+.5-1e-8:continue
     clear=mouth-np.nanmax(bo[ix]);reserve=np.nanmin(outer[bore])-floor;reservebase=np.nanmin(outer[ix])-base
     if clear>=.15 and reserve>=1.2 and np.isfinite(bo[ix]).all() and np.isfinite(outer[ix]).all():
      results.append(dict(name=row['name'],radius=radius,gap=gap,thickness=thick,mouth=mouth,floor=floor,base=round(float(base),3),clearance=float(clear),bore_outer_reserve=float(reserve),base_outer_reserve=float(reservebase),overlap=1.,samples=int(ix.sum())))
 print(row['name'],len(results),'min outer',np.nanmin(outer[rad<=4.3]),'body max',np.nanmax(bo[rad<=4.3]),flush=True)
 np.savez(D/(row['name']+'_rays.npz'),q=q,outer=outer,body=bo,hits=np.array(h,dtype=object))
(D/'chest_screen.json').write_text(json.dumps(results,indent=2));print('done',flush=True)
