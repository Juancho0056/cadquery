"""Read-only CAD42 interface audit, assembly coordinates."""
import json
from pathlib import Path
import numpy as np
from cad07_body_reference import body,npz
from build_boot_CAD33 import locator,hits
from build_base_CAD33 import CENTERS,SOLE_DATUM,COVER_SEAT_DEPTH,MAGNET_SEAT_DEPTH

def main():
    project=Path(__file__).resolve().parent.parent
    folder=project/'generated'/'CAD33'
    manifest=json.loads((folder/'manifest.json').read_text(encoding='utf-8'))
    refs=body(project/'master')
    report={'revision':'CAD42','status':'measurement only; no cut or print approval','sides':{}}
    for side in ('L','R'):
        v,f=refs['Foot_'+side]
        n=manifest['boot_assets'][side]
        w,g=npz(folder/(n+'.npz'),manifest['assets'][n]['sha256'])
        fl,bl=locator(v,f),locator(w,g)
        samples=[]
        for x in np.arange(v[:,0].min(),v[:,0].max()+.01,.25):
            for y in np.arange(v[:,1].min(),v[:,1].max()+.01,.25):
                p=hits(fl,float(x),float(y))
                q=hits(bl,float(x),float(y))
                if p and q:
                    samples.append([round(float(x),3),round(float(y),3),p,q])
        center=np.mean([v.min(0),v.max(0)],axis=0)
        profiles=[]
        for label,xy in [('foot_bounds_center',center[:2]),('platform_center',CENTERS[side])]:
            x,y=xy
            rings=[]
            for r in (0,1,2,2.9,3.1,3.5,4.7):
                for a in np.linspace(0,2*np.pi,16,endpoint=False):
                    xx,yy=x+r*np.cos(a),y+r*np.sin(a)
                    rings.append(dict(r=r,xy=[float(xx),float(yy)],foot=hits(fl,xx,yy),boot=hits(bl,xx,yy)))
            profiles.append(dict(label=label,xy=list(xy),rings=rings))
        report['sides'][side]=dict(foot_bounds=[v.min(0).tolist(),v.max(0).tolist()],boot_bounds=[w.min(0).tolist(),w.max(0).tolist()],platform_pocket_top=SOLE_DATUM+COVER_SEAT_DEPTH+MAGNET_SEAT_DEPTH,profiles=profiles,grid=samples)
    path=project/'generated'/'CAD42_interface_audit.json'
    path.write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps({s:{k:v for k,v in d.items() if k not in ('grid','profiles')} for s,d in report['sides'].items()},indent=2))
    print(path)
if __name__=='__main__':main()
