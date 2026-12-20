"""CAD46: conservative voxel design study, not printable geometry.
Run after CAD45. No baseline meshes are modified.
"""
from pathlib import Path
import json
import numpy as np
from scipy.ndimage import distance_transform_edt, label

def main():
    root=Path(__file__).resolve().parent.parent/'generated'
    src=root/'CAD45_audit'
    out=root/'CAD46_study'
    out.mkdir(parents=True,exist_ok=True)
    report={'revision':'CAD46','status':'design study only','physical_approval':False,'sides':{}}
    for side in ['L','R']:
        with np.load(src/(side+'_sections.npz')) as d:
            h=float(d['spacing'])
            b=d['body'].astype(bool)
            a=d['armor'].astype(bool)
            parts={k:d['part_'+k].astype(bool) for k in ('shoulder','gold','wrist','glove')}
            origin=d['origin']
            db=distance_transform_edt(~b,sampling=h)
            # Identify facing surfaces along horizontal rays: body then free space then armor.
            facing=np.zeros_like(b)
            for axis in (0,1):
                for sign in (1,-1):
                    bb=np.moveaxis(b,axis,0)[::sign]
                    aa=np.moveaxis(a,axis,0)[::sign]
                    ff=np.zeros_like(bb)
                    last=np.full(bb.shape[1:],-10000,dtype=np.int32)
                    for i in range(len(bb)):
                        last[bb[i]]=i
                        hit=aa[i] & ((i-last)*h<=4) & (last>=0)
                        for j in range(1,min(i+1,int(4/h)+1)):
                            ff[i-j]|=hit & (last<i-j)
                        last[aa[i]]=-10000
                    facing|=np.moveaxis(ff[::sign],0,axis)
            eligible=facing & ~a & ~b & (db>=.5)
            # Nearest part owns each voxel; preserve glove and a seam buffer.
            dist=[distance_transform_edt(~parts[k],sampling=h) for k in parts]
            ds=np.stack(dist)
            owner=ds.argmin(axis=0)
            ordered=np.partition(ds,1,axis=0)
            eligible &= (ordered[1]-ordered[0]>=.5) & (ordered[0]<=2)
            additions={}
            stats={}
            for i,k in enumerate(parts):
                q=eligible & (owner==i) if k!='glove' else np.zeros_like(b)
                # Retain only components attached to the existing part.
                lab,n=label(q|parts[k])
                ids=np.unique(lab[parts[k]])
                ids=ids[ids!=0]
                q &= np.isin(lab,ids)
                additions[k]=q
                stats[k]={'candidate_mm3':float(q.sum()*h**3),'body_overlap_voxels':int((q&b).sum()),'armor_overlap_voxels':int((q&a).sum())}
            np.savez_compressed(out/(side+'_study.npz'),origin=origin,spacing=h,body=b,armor=a,**{'add_'+k:v for k,v in additions.items()})
            report['sides'][side]=stats
    report['limitations']=['No magnet keepout validation','No extraction validation','No mesh generation','Horizontal ray screening misses oblique surfaces','Seam overlap intentionally deferred']
    (out/'study.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps(report,indent=2))
if __name__=='__main__':main()
