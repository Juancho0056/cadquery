"""Compare HS03 with V5 at interfaces and measure sampled collision sections."""
import sys,json
from pathlib import Path
import numpy as np,trimesh as tm
from shapely.geometry import Polygon,Point
from .measure import read_objects,locator
from .validate import intersections
from .pelvis import C,SPECS,polygon

def section(m,z):
    s=m.section([0,0,1],[0,0,z]);g=Polygon()
    if s:
        for a in s.discrete:
            if len(a)>3:g=g.symmetric_difference(Polygon(a[:,:2]).buffer(0))
    return g

def check(source,out):
    out=Path(out);objs=read_objects(source);old=tm.Trimesh(*objs[9],process=False);new=tm.load(out/'pelvis.stl');a=locator(old.vertices,old.faces);b=locator(new.vertices,new.faces);dz=np.array([0.,0.,1.]);err=0.;count=0;bad=0
    for x in np.arange(-17,17.01,.55)+C[0]:
        for y in np.arange(-16,19.01,.55):
            p=np.array([x,y,0.]);h=intersections(a,p,dz);k=intersections(b,p,dz);count+=1
            if len(h)!=len(k):bad+=1;continue
            if h:err=max(err,float(np.max(np.abs(np.array(h)-k))))
    mag=[]
    for y in (-10.052579,14.607419):
        vals=[];maxerr=0.;n=0
        for r in np.arange(0,3.2,.3):
            for t in np.linspace(0,2*np.pi,max(1,int(2*np.pi*r/.3)),endpoint=False):
                p=np.array([C[0]+r*np.cos(t),y+r*np.sin(t),0.]);h=intersections(a,p,dz);k=intersections(b,p,dz);assert len(h)==len(k) and len(h)==2,(y,h,k);n+=1;maxerr=max(maxerr,float(np.max(np.abs(np.array(h)-k))));vals.append(h[-1]-h[0])
        mag.append({'center_y':y,'samples':n,'max_interval_delta_mm':maxerr,'min_floor_mm':min(vals)})
    assert bad==0 and err<.02,(bad,err)
    parts={i:tm.Trimesh(*objs[i],process=False) for i in (1,2,3,4,7,8,10)};worst=0.;baseline=0.;added=0.;checks=0
    for z in np.arange(17.71,21.86,.20):
        g=section(new,z);g0=section(old,z)
        for i,m in parts.items():
            if not m.bounds[0,2]<z<m.bounds[1,2]:continue
            p=section(m,z);before=g0.intersection(p).area;after=g.intersection(p).area;checks+=1;baseline=max(baseline,before);worst=max(worst,after);added=max(added,after-before)
    assert added<.005 and worst<.005,(added,worst)
    crowns=[];report=json.loads((out/'build.json').read_text())
    for spec,stats in zip(SPECS,report['panels']):
        angle,w,z0,z1,rise,bevel=spec;theta=np.deg2rad(angle);d=np.array([np.cos(theta),np.sin(theta),0.]);t=np.array([-d[1],d[0],0.]);poly=Polygon(polygon(w-bevel,z0+bevel,z1-bevel,.40));maxerr=0.;n=0
        for u in np.linspace(-w+bevel,w-bevel,17):
            for z in np.linspace(z0+bevel,z1-bevel,9):
                if not poly.buffer(-.06).covers(Point(u,z)):continue
                h=intersections(b,C+t*u+np.array([0.,0.,z]),d);expected=np.array([u,z-20,1.])@stats['crown_plane']+stats['crown_offset'];maxerr=max(maxerr,abs(h[-1]-expected));n+=1
        assert maxerr<.025,(angle,maxerr);crowns.append({'angle_deg':angle,'samples':n,'max_planarity_error_mm':maxerr})
    assert new.is_volume and new.is_watertight and len(new.split())==1
    assert tm.load(out/'Carcasa_pelvica_HS03.stl').is_volume
    assert abs(new.bounds[1,2]-old.bounds[1,2])<.01
    r={'closed':new.is_watertight,'components':len(new.split()),'inner_vertical_rays':count,'inner_changed_intervals':bad,'inner_max_delta_mm':err,'magnets':mag,'collision_sections_tested':checks,'max_overlap_mm2':worst,'max_added_overlap_mm2':added,'crowns':crowns,'dorsal_pelvis_vertical_gap_mm':float(objs[10][0][:,2].min()-new.bounds[1,2])}
    (out/'validation.json').write_text(json.dumps(r,indent=2));print(json.dumps(r,indent=2));return r
if __name__=='__main__':check(sys.argv[1],sys.argv[2])
