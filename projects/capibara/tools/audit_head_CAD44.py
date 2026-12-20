"""CAD44: read-only central magnet interface audit; CAD34/CAD41 untouched."""
import json
from pathlib import Path
import numpy as np
from cad07_body_reference import body
from cad34_assembly import load
from cad32_magnet_audit import locator,hits

def main():
    project=Path(__file__).resolve().parent.parent
    prior=json.loads((project/'generated'/'CAD34'/'manifest.json').read_text(encoding='utf-8'))
    parts=load(project,prior)
    refs=body(project/'master')
    models={k:refs[k] for k in ('Nose_mouth','Muzzle','Body_upper')}
    models.update({k:parts[prior['head_assets'][k]] for k in ('mask','helmet')})
    locs={k:locator(d) for k,d in models.items()}
    v= models['Nose_mouth'][0]
    lo,hi=v.min(0),v.max(0)
    def ray(x,z):
        return {k:hits(l,[float(x),-60,float(z)],[float(x),40,float(z)],1) for k,l in locs.items()}
    rows=[]
    for x in np.arange(lo[0],hi[0]+.001,.25):
        for z in np.arange(lo[2],hi[2]+.001,.25):
            q=ray(x,z)
            if not q['Nose_mouth']:continue
            n=q['Nose_mouth'][0]
            m=q['mask']
            gap=float(n-m[1]) if len(m)==2 else None
            rows.append(dict(x_mm=float(x),z_mm=float(z),intervals_y_mm=q,gap_mm=gap))
    report=dict(revision='CAD44',baseline='CAD34',physical_approval=False,
        status='interface audit only; magnet axis and installed face must be confirmed',
        bounds_mm={k:[d[0].min(0).tolist(),d[0].max(0).tolist()] for k,d in models.items()},
        ray_direction=[0,1,0],grid_spacing_mm=.25,samples=rows)
    out=project/'generated'/'CAD44_interface_audit.json'
    out.write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps(dict(output=str(out),samples=len(rows),bounds_mm=report['bounds_mm']),indent=2))
if __name__=='__main__':main()
