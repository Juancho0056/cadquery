import sys,json
from pathlib import Path
import numpy as np, trimesh as tm, vtk
from .measure import locator, rear, read_objects

def intersections(loc,p,d):
    pts=vtk.vtkPoints(); ids=vtk.vtkIdList();loc.IntersectWithLine(p+60*d,p-60*d,1e-6,pts,ids)
    a=sorted(float(np.dot(np.array(pts.GetPoint(k))-p,d)) for k in range(pts.GetNumberOfPoints()));return [v for i,v in enumerate(a) if i==0 or v-a[i-1]>1e-4]
def validate(source,stl,ref):
    m=tm.load(stl); dl=locator(m.vertices,m.faces);objs=read_objects(source);ls=[locator(*objs[i]) for i in (2,4,7,8)]; gaps=[];overlap=0;miss=0
    for z in np.arange(25.2,53.21,.4):
        for x in np.arange(-23,23.01,.4)+.018711:
            p=np.array([x,0,z]); hits=intersections(dl,p,np.array([0.,1.,0.]));
            if len(hits)<2:continue
            y=rear(ls,x,z)
            if not np.isfinite(y):miss+=1;continue
            gap=hits[0]-y;gaps.append(gap);overlap+=gap<-.03
    pockets=[]
    for mag in ref['magnets']:
        c=np.array(mag['center']);n=np.array(mag['normal']);u=np.cross(n,[0,0,1]);u/=np.linalg.norm(u);v=np.cross(n,u);roof=[];floors=[];bad=0
        for rr in np.arange(0,3.25,.3):
            for t in np.linspace(0,2*np.pi,max(1,int(2*np.pi*rr/.3)),endpoint=False):
                h=intersections(dl,c+rr*(np.cos(t)*u+np.sin(t)*v),n)
                if len(h)<2 or len(h)%2 or abs(h[0]-2.90)>.03:bad+=1;continue
                roof.append(h[1]-h[0]);floors.append(h[0])
        pockets.append({'roof_min_mm':min(roof),'floor_min_mm':min(floors),'floor_max_mm':max(floors),'inconclusive_rays':bad,'sampled_rays':len(roof)+bad})
    return {'watertight':m.is_watertight,'volume':m.is_volume,'components':len(m.split()),'triangles':len(m.faces),'body_sample_count':len(gaps),'body_min_gap_y_mm':min(gaps),'body_overlaps_gt_0_03mm':overlap,'missing_body_rays':miss,'pockets':pockets}
if __name__=='__main__':
    r=validate(sys.argv[1],sys.argv[2],json.loads(Path(sys.argv[3]).read_text()));print(json.dumps(r,indent=2));Path(sys.argv[4]).write_text(json.dumps(r,indent=2))
