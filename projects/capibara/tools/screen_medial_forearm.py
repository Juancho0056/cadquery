#!/usr/bin/env python3
"""R13.04W screening: medial clearance, paired ray comparisons and fail-closed gate."""
import argparse, hashlib, json, zipfile
from pathlib import Path
import numpy as np
import vtk
from audit_arm_thickness import mesh, audit, SOURCE
from reinforce_forearms import displacement, smooth, window, load
from reinforce_forearms_v import opposite, check_geometry, CENTERS

def body(z,name):
    row=next(r for r in json.loads(z.read('Body_validation.json'))['parts'] if r['name']==name)
    v=[];f=[]
    for line in z.read(name+'.obj').decode().splitlines():
        a=line.split()
        if not a:continue
        if a[0]=='v':v.append(list(map(float,a[1:4])))
        elif a[0]=='f':
            ids=[int(k.split('/')[0])-1 for k in a[1:]]
            f.extend([[ids[0],ids[j],ids[j+1]] for j in range(1,len(ids)-1)])
    if len(v)!=row['vertices']:raise ValueError('Unexpected body inventory')
    return np.asarray(v)+row['assembly_origin_mm'],np.asarray(f)

def stats(t):
    return dict(valid=len(t),p05_mm=float(np.quantile(t,.05)),median_mm=float(np.median(t)),below08=int((t<.8).sum()),below08_fraction=float((t<.8).mean()))

def medial(p,n):
    return (p[:,0]>-39)&(p[:,2]>35)&(p[:,2]<51)&(n[:,0]>.7)

def independent(v,f):
    p,n,t,ok,_=audit(v,f)
    return {'global':stats(t[ok]),'medial':stats(t[ok&medial(p,n)])}

def paired(v,f,targets,n=40000):
    tri=v[f];cross=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]);area=np.linalg.norm(cross,axis=1)
    rng=np.random.default_rng(1512);ix=rng.choice(len(f),n,p=area/area.sum())
    r=rng.random((n,2));r[r.sum(1)>1]=1-r[r.sum(1)>1];results=[]
    for w in [v,*targets]:
        tr=w[f];cr=np.cross(tr[:,1]-tr[:,0],tr[:,2]-tr[:,0]);norm=cr/np.maximum(np.linalg.norm(cr,axis=1)[:,None],1e-30)
        p=tr[ix,0]+r[:,0,None]*(tr[ix,1]-tr[ix,0])+r[:,1,None]*(tr[ix,2]-tr[ix,0]);nn=norm[ix]
        m=mesh(w,f);loc=vtk.vtkStaticCellLocator();loc.SetDataSet(m);loc.BuildLocator()
        tt=vtk.reference(0.);xx=[0.,0.,0.];pc=[0.,0.,0.];sid=vtk.reference(0);cid=vtk.reference(0);th=np.full(n,np.nan);cos=np.full(n,np.nan)
        for j,(pt,d) in enumerate(zip(p,nn)):
            if loc.IntersectWithLine(pt-d*.002,pt-d*60,1e-8,tt,xx,pc,sid,cid):
                th[j]=np.linalg.norm(np.array(xx)-pt);cos[j]=np.dot(norm[int(cid)],d)
        results.append((p,nn,th,np.isfinite(th)&(cos<-.5)))
    p,nn,t,ok=results[0];reg=medial(p,nn);report=[]
    for _,_,u,valid in results[1:]:
        row={}
        for label,region in [('global',np.ones(n,dtype=bool)),('medial',reg)]:
            m=region&ok&valid
            row[label]=dict(before=stats(t[m]),after=stats(u[m]),lost=int((region&ok&~valid).sum()),gained=int((region&~ok&valid).sum()),new_below08=int(((t[m]>=.8)&(u[m]<.8)).sum()),fixed=int(((t[m]<.8)&(u[m]>=.8)).sum()))
        report.append(row)
    return report

def run(source,out):
    with source.open('rb') as f:
        if hashlib.file_digest(f,'sha256').hexdigest()!=SOURCE:raise ValueError('Wrong archive')
    with zipfile.ZipFile(source) as z:
        orig,f=load(z,'R13_04R_Antebrazo_L.npz');rv,rf=load(z,'R13_04S_Antebrazo_R.npz')
        if not(np.array_equal(orig*[-1,1,1],rv) and np.array_equal(f[:,[0,2,1]],rf)):raise ValueError('Mirror mismatch')
        v=orig.copy();v[:,1]+=displacement(orig);v[:,1]-=opposite(orig);check_geometry(orig,v,f)
        x,y,zz=orig.T;protect=np.minimum(*[np.linalg.norm(orig-c,axis=1) for c in CENTERS])
        weight=smooth((x+39)/3)*window(zz,35,37,48,51)*smooth((protect-5.5)/2)
        ids=np.flatnonzero(weight>0);limits=np.full(len(ids),np.inf);clearance=[]
        for side,sign in [('L',1),('R',-1)]:
            for name in ['Body_upper','Hand_'+side,'R13_04M_Union_'+side,'R13_04M_Mano_'+side,'R13_04R_Hombrera_'+side]:
                vv,ff=body(z,name) if name in ['Body_upper','Hand_'+side] else load(z,name+'.npz')
                imp=vtk.vtkImplicitPolyDataDistance();imp.SetInput(mesh(vv,ff))
                d=np.array([imp.EvaluateFunction(q) for q in v[ids]*[sign,1,1]])
                limits=np.minimum(limits,d)
                clearance.append(dict(side=side,neighbor=name,min_signed_mm=float(d.min()),negative=int((d<0).sum())))
    baseline=independent(v,f);trials=[];targets=[]
    for amp in [.5,.8,1.]:
        delta=np.zeros(len(v));delta[ids]=np.minimum(amp*weight[ids],np.maximum(0,limits-.6)*.85)
        w=v.copy();w[:,0]+=delta;check_geometry(orig,w,f);targets.append(w)
        trials.append(dict(amplitude_mm=amp,moved_vertices=int((delta>0).sum()),max_displacement_mm=float(delta.max()),independent=independent(w,f)))
    comparisons=paired(v,f,targets)
    for row,comparison in zip(trials,comparisons):
        row['paired']=comparison
        row['screen_pass']=bool(row['independent']['medial']['p05_mm']>=baseline['medial']['p05_mm'] and comparison['medial']['lost']==0 and comparison['global']['new_below08']==0)
    report={'source_sha256':SOURCE,'status':'screening only; no geometry promoted','region_vertices':len(ids),'proposed_clearance_guard_mm':.6,'baseline':baseline,'clearance':clearance,'trials':trials}
    out.mkdir(parents=True,exist_ok=False)
    (out/'report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    # Deliberately never export a production asset, even if a future trial passes.
    return report
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('output',type=Path);a=p.parse_args();print(json.dumps(run(a.source,a.output),indent=2))
