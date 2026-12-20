"""CAD45 phase 1: measure current assembled arms, without changing any mesh."""
import json,hashlib
from pathlib import Path
import numpy as np
from scipy.ndimage import distance_transform_edt
from cad07_body_reference import body,npz
from cad34_assembly import paths
from build_torso_CAD25 import grid

H=.25
def main():
    project=Path(__file__).resolve().parent.parent
    manifest=json.loads((project/'generated/CAD34/manifest.json').read_text(encoding='utf-8'))
    refs=body(project/'master')
    sources=paths(project,manifest)
    report=dict(revision='CAD45',baseline='CAD12/CAD13/CAD14',spacing_mm=H,physical_approval=False,sides={})
    for side,key in [('L','left_assets'),('R','right_assets')]:
        assets=manifest[key]
        meshes={role:npz(sources[n],manifest['assets'][n]['sha256']) for role,n in assets.items()}
        points=np.vstack([v for v,f in meshes.values()])
        lo=np.floor((points.min(0)-2)/H)*H
        hi=np.ceil((points.max(0)+2)/H)*H
        shape=tuple((np.rint((hi-lo)/H).astype(int)+1).tolist())
        def vox(d):return grid(*d,lo,shape).astype(bool)
        b=vox(refs['Body_upper'])|vox(refs['Hand_'+side])
        shells={k:vox(d) for k,d in meshes.items()}
        union=np.logical_or.reduce(list(shells.values()))
        db=distance_transform_edt(~b,sampling=H)
        da=distance_transform_edt(~union,sampling=H)
        # Only the region between nearby body and shell surfaces is counted.
        gap=(~b)&(~union)&(db<=4)&(da<=4)
        rows=[]
        for i in range(shape[2]):
            if not b[:,:,i].any() or not union[:,:,i].any():continue
            q=gap[:,:,i]
            rows.append(dict(z_mm=round(float(lo[2]+i*H),3),gap_area_mm2=float(q.sum()*H**2),
                body_area_mm2=float(b[:,:,i].sum()*H**2),roles={k:float(v[:,:,i].sum()*H**2) for k,v in shells.items()}))
        pairs=[]
        keys=list(shells)
        for i,k in enumerate(keys):
            for j in keys[i+1:]:
                d=distance_transform_edt(~shells[k],sampling=H)
                q=shells[j]
                pairs.append(dict(a=k,b=j,overlap_voxels=int((shells[k]&q).sum()),min_sampled_distance_mm=float(d[q].min()) if q.any() else None))
        report['sides'][side]=dict(assets={k:dict(name=n,sha256=manifest['assets'][n]['sha256']) for k,n in assets.items()},
            origin_mm=lo.tolist(),shape=shape,nearby_void_mm3=float(gap.sum()*H**3),
            body_overlap_voxels={k:int((v&b).sum()) for k,v in shells.items()},pairs=pairs,sections=rows)
        out=project/'generated/CAD45_audit'
        out.mkdir(parents=True,exist_ok=True)
        np.savez_compressed(out/(side+'_sections.npz'),origin=lo,spacing=H,body=b,armor=union,nearby_void=gap,**{'part_'+k:v for k,v in shells.items()})
    report['status']='sampled diagnostic only; nearby void includes open exterior; no geometry changed'
    out=project/'generated/CAD45_audit/audit.json'
    out.write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps(dict(output=str(out),sides={k:{x:y for x,y in v.items() if x!='sections'} for k,v in report['sides'].items()}),indent=2))
if __name__=='__main__':main()
