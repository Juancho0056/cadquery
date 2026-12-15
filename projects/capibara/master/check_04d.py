from pathlib import Path
import numpy as np,json
D=Path(__file__).resolve().parent
exec((D/'audit_magnets.py').read_text().split('B=body')[0])
def load(fn):
 a=np.load(D/fn);return a['vertices'].astype(float),a['faces']
rows=read('R13_04D_Report.json')
for row in rows:
 s=next(x for x in read('R12C21A_Report.json')['arm_proposed_seats'] if x['name']=='arm_'+row['side']);c=np.array(s['center']);n=np.array(s['normal']);m=load(f'Brazo_Completo_{row["side"]}_R13_04D.npz');q=grid(3.0);h=rays(m,c,n,q);floor=np.array([a[0] if len(a) else np.nan for a in h]);row['magnetic_disk_rays']=len(h);row['magnetic_disk_hits']=int(np.isfinite(floor).sum());row['floor_range_mm']=[float(np.nanmin(floor)),float(np.nanmax(floor))];row['floor_error_max_mm']=float(np.nanmax(abs(floor-5.0)));print(row['side'],row['magnetic_disk_hits'],row['floor_range_mm'],flush=True)
(D/'R13_04D_Report.json').write_text(json.dumps(rows,indent=2))
