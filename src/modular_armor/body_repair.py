"""Local-frame repair of magnetic channels. Input: original and revised body plates.
Matching indexed topology required. No third-party geometry bundled. Units mm."""
import argparse,json,zipfile,hashlib
from pathlib import Path
import numpy as np
import trimesh as tm
from lxml import etree as E
from shapely.geometry import Polygon,box
Q=lambda s:'{http://schemas.microsoft.com/3dmanufacturing/core/2015/02}'+s
MODEL='3D/Objects/object_1.model'
CX=41.141
N=np.array([.821,0,-.571]);N/=np.linalg.norm(N)
T=np.array([-N[2],0,N[0]])
Y=np.array([0.,1.,0.])
SLOT_WIDTH=6.2
SLOT_THICKNESS=2.8

def read(path):
    with zipfile.ZipFile(path) as z:return E.fromstring(z.read(MODEL))
def object_mesh(root,oid=1):
    ob=root.find(Q('resources')).find(f"{Q('object')}[@id='{oid}']")
    mesh=ob.find(Q('mesh'));verts=mesh.find(Q('vertices'));tris=mesh.find(Q('triangles'))
    v=np.array([[float(p.get(k)) for k in 'xyz'] for p in verts]);f=np.array([[int(p.get(k)) for k in ('v1','v2','v3')] for p in tris]);return ob,verts,tris,v,f

def repair(a,b,faces,shift=2.8,torso_shift=.6):
    if a.shape!=b.shape:raise ValueError('Reference and revision must have identical indexed topology')
    d=np.linalg.norm(a-b,axis=1);out=b.copy();arms=[];changes=[];mask_all=np.zeros(len(a),bool)
    for sign in (1,-1):
        v=a.copy();v[:,0]=CX+sign*(v[:,0]-CX)
        mask=(d>.001)&(v[:,0]<15)&(v[:,2]<40)
        if not 150<=mask.sum()<=152:raise ValueError(f'Unexpected arm selection: {mask.sum()}')
        p=v[mask];q=np.c_[p@N,p[:,1],p@T];old=q.copy()
        oldmid=(-8.918-6.808)/2;newmid=oldmid+shift
        q[:,0]=newmid+(q[:,0]-oldmid)*SLOT_THICKNESS/2.11
        q[:,1]=35.141+(q[:,1]-35.141)*SLOT_WIDTH/5.39
        center_t=21.62;top=q[:,2]>center_t;q[top,2]=center_t+(q[top,2]-center_t)*SLOT_WIDTH/5.39
        mouth=old[:,2]<20;q[mouth,2]=old[mouth,2]-(q[mouth,0]-old[mouth,0])*.175
        p=q[:,0,None]*N+q[:,1,None]*Y+q[:,2,None]*T;p[:,0]=CX+sign*(p[:,0]-CX)
        out[mask]=p;mask_all|=mask;arms.append({'side':sign,'changed_vertices':int(mask.sum()),'inward_shift_mm':shift})
    for label,mask,delta in [('front_left',(a[:,0]>24)&(a[:,0]<34)&(a[:,1]<13)&(a[:,2]<40),torso_shift),('front_right',(a[:,0]>48)&(a[:,0]<58)&(a[:,1]<13)&(a[:,2]<40),torso_shift),('rear_lower',(abs(a[:,0]-CX)<5)&(a[:,1]>55)&(a[:,2]<10),-torso_shift)]:
        mask &= d>.001
        if mask.sum()<100:raise ValueError(f'Unexpected slot selection: {label} {mask.sum()}')
        out[mask,1]+=delta;mask_all|=mask;changes.append({'slot':label,'changed_vertices':int(mask.sum()),'inward_shift_mm':abs(delta)})
    m=tm.Trimesh(out,faces,process=False)
    assert m.is_volume and m.is_watertight and len(m.split(only_watertight=False))==1
    assert np.array_equal(out[~mask_all],b[~mask_all])
    assert np.allclose(m.bounds,tm.Trimesh(b,faces,process=False).bounds,atol=1e-7)
    return out,{'arms':arms,'torso':changes,'changed_vertices':int(mask_all.sum()),'closed':True,'bounds_mm':m.bounds.tolist(),'unchanged_vertices_outside_selection':True}

def polys(m,n,t,frame):
    sec=m.section(n,n*t)
    if sec is None:return []
    return [Polygon(frame(l)).buffer(0) for l in sec.discrete if len(l)>3]

def arm_measure(m,sign):
    m=m.copy();m.vertices[:,0]=CX+sign*(m.vertices[:,0]-CX)
    vals=[];widths=[];depths=[];bad=[]
    for tt in np.arange(15.6,24.65,.15):
        ps=polys(m,T,tt,lambda l:np.c_[l@N,l[:,1]])
        outer=max(ps,key=lambda p:p.area);holes=[p for p in ps if p.area<40 and -10<p.centroid.x<-2 and 31<p.centroid.y<39]
        if len(holes)!=1 or not outer.covers(holes[0]):bad.append(float(tt));continue
        h=holes[0];vals.append(h.boundary.distance(outer.boundary))
        if tt<=21.4:
            widths.append(h.bounds[3]-h.bounds[1]);depths.append(h.bounds[2]-h.bounds[0])
    if bad or not vals:raise ValueError(f'Open or inconclusive arm section: {sign}: {bad}')
    result={'side':sign,'sections':len(vals),'min_sampled_wall_mm':float(min(vals)),'width_min_mm':float(min(widths)),'width_max_mm':float(max(widths)),'thickness_min_mm':float(min(depths)),'thickness_max_mm':float(max(depths))}
    assert result['min_sampled_wall_mm']>1.15 and result['width_min_mm']>6.15 and result['thickness_min_mm']>2.75,result
    return result

def arm_insertion(m,sign,shift=2.8):
    m=m.copy();m.vertices[:,0]=CX+sign*(m.vertices[:,0]-CX)
    max_area=0.;count=0
    for tt in np.arange(10.,24.622,.12):
        ps=polys(m,T,tt,lambda l:np.c_[l@N,l[:,1]]);solid=Polygon()
        for p in ps:solid=solid.symmetric_difference(p)
        mid=-7.863+shift;half=3 if tt<=21.62 else np.sqrt(max(0,9-(tt-21.62)**2))
        k=box(mid-1.35,35.141-half,mid+1.35,35.141+half)
        max_area=max(max_area,k.intersection(solid).area);count+=1
    assert max_area<1e-4,(sign,max_area)
    return {'side':sign,'sampled_swept_sections':count,'max_intersection_mm2':max_area}

def torso_measure(m):
    specs=[(29.257,7.988,'front_left'),(53.024,7.988,'front_right'),(31,59.53,'rear_left'),(51.3,59.53,'rear_right'),(41.146,59.662,'rear_lower')]
    vals={name:[] for _,_,name in specs}
    for z in np.arange(.5,25,.25):
        ps=polys(m,np.array([0.,0.,1.]),z,lambda l:l[:,:2]);outer=max(ps,key=lambda p:p.area)
        for x,y,name in specs:
            h=[p for p in ps if p.area<40 and abs(p.centroid.x-x)<3 and abs(p.centroid.y-y)<3]
            if len(h)==1:vals[name].append(h[0].boundary.distance(outer.boundary) if outer.covers(h[0]) else -1)
    r={k:{'sections':len(v),'min_sampled_wall_mm':float(min(v))} for k,v in vals.items() if v}
    assert len(r)==5 and all(v['min_sampled_wall_mm']>=1.5 for v in r.values()),r
    return r

def run(reference,revision,output):
    ar=read(reference);br=read(revision);_,_,_,a,fa=object_mesh(ar);_,vertices,_,b,fb=object_mesh(br)
    assert np.array_equal(fa,fb),'Mismatched topology'
    orig_others=[E.tostring(o) for o in br.find(Q('resources')).findall(Q('object')) if o.get('id')!='1']
    out,report=repair(a,b,fb);m=tm.Trimesh(out,fb,process=False)
    report['arm_validation']=[arm_measure(m,s) for s in (1,-1)]
    report['torso_validation']=torso_measure(m)
    report['arm_insertion']=[arm_insertion(m,s) for s in (1,-1)]
    for i in np.flatnonzero(np.linalg.norm(out-b,axis=1)>1e-8):
        for j,k in enumerate('xyz'):vertices[i].set(k,f'{out[i,j]:.8f}')
    assert orig_others==[E.tostring(o) for o in br.find(Q('resources')).findall(Q('object')) if o.get('id')!='1']
    with zipfile.ZipFile(revision) as zin,zipfile.ZipFile(output,'w',zipfile.ZIP_DEFLATED) as zout:
        for name in zin.namelist():zout.writestr(name,E.tostring(br,encoding='utf-8',xml_declaration=True) if name==MODEL else zin.read(name))
    with zipfile.ZipFile(output) as z:assert z.testzip() is None
    _,_,_,vv,ff=object_mesh(read(output));assert np.allclose(vv,out,atol=1e-7) and np.array_equal(ff,fb)
    report.update(reference_sha256=hashlib.sha256(Path(reference).read_bytes()).hexdigest(),revision_sha256=hashlib.sha256(Path(revision).read_bytes()).hexdigest(),output_sha256=hashlib.sha256(Path(output).read_bytes()).hexdigest(),other_nine_objects_preserved=True,physical_test='NOT_RUN',assembly_fit='NOT_RUN',continuous_collision='NOT_RUN')
    Path(output).with_suffix('.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
    return m

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('reference');p.add_argument('revision');p.add_argument('output');a=p.parse_args();run(a.reference,a.revision,a.output)
