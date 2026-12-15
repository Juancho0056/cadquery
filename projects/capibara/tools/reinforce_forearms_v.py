#!/usr/bin/env python3
"""R13.04V: extend the experimental U reinforcement onto the opposite exterior panel."""
import argparse, hashlib, json, zipfile
from pathlib import Path
import numpy as np
import vtk
from audit_arm_thickness import audit, mesh, SOURCE
from reinforce_forearms import smooth, window, displacement, load

CENTERS = np.array([[-44.5,-7.5,38.5],[-58.45,-.5,35.5]])

def opposite(v):
    x,y,z=v.T
    distance=np.minimum(*[np.linalg.norm(v-c,axis=1) for c in CENTERS])
    mask=smooth((distance-5.5)/2)*smooth((z-35)/2)
    return window(x,-53,-50,-36,-33)*window(z,35,38,47,50)*smooth((-y-9.6)/2)*mask

def measure(v,f):
    p,n,t,ok,_=audit(v,f)
    region=ok&(p[:,1]<-9.6)&(p[:,2]>35)&(p[:,2]<50)&(p[:,0]>-53)&(p[:,0]<-33)&(n[:,1]<-.7)
    def stats(m):
        w=t[m]
        return dict(valid=len(w),p01_mm=float(np.quantile(w,.01)),p05_mm=float(np.quantile(w,.05)),median_mm=float(np.median(w)),below_0_8_fraction=float(np.mean(w<.8)),below_0_8_count=int((w<.8).sum()))
    return dict(global_=stats(ok),negative_y_region=stats(region))

def check_geometry(v,w,f):
    changed=np.any(v!=w,axis=1)
    for c in CENTERS:
        if np.any(changed&(np.linalg.norm(v-c,axis=1)<5.5)):raise ValueError('Protected seat moved')
    if np.any(changed&(v[:,2]<35)):raise ValueError('Protected wrist moved')
    a=v[f];b=w[f];affected=np.any(changed[f],axis=1)
    n=np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0]);m=np.cross(b[:,1]-b[:,0],b[:,2]-b[:,0])
    if np.any(np.einsum('ij,ij->i',n[affected],m[affected])<=0):raise ValueError('Affected triangle flipped')
    return int(changed.sum())

def run(source,out):
    with source.open('rb') as f:
        if hashlib.file_digest(f,'sha256').hexdigest()!=SOURCE:raise ValueError('Wrong source ZIP')
    with zipfile.ZipFile(source) as z:
        v,f=load(z,'R13_04R_Antebrazo_L.npz');rv,rf=load(z,'R13_04S_Antebrazo_R.npz')
        if not (np.array_equal(v*[-1,1,1],rv) and np.array_equal(f[:,[0,2,1]],rf)):raise ValueError('Non-symmetric source')
        u=v.copy();u[:,1]+=displacement(v)
        check_geometry(v,u,f)
        d=opposite(v)
        report={'status':'experimental screening; NOT print approved','source_sha256':SOURCE,'original':measure(v,f),'U':measure(u,f),'trials':[]}
        for amp in (.65,1.,1.4):
            w=u.copy();w[:,1]-=amp*d
            changed=check_geometry(v,w,f)
            report['trials'].append(dict(amplitude_mm=amp,changed_vertices=changed,**measure(w,f)))
        best=min(report['trials'],key=lambda r:r['global_']['below_0_8_fraction'])
        if best['amplitude_mm']!=1. or best['global_']['below_0_8_fraction']>=report['U']['global_']['below_0_8_fraction']:raise ValueError('Trial ordering changed; review manually')
        w=u.copy();w[:,1]-=d
        changed=np.any(w!=u,axis=1)
        checks={}
        for side,sign in [('L',1),('R',-1)]:
            for name in [f'R13_04R_Hombrera_{side}.npz',f'R13_04M_Union_{side}.npz',f'R13_04M_Mano_{side}.npz']:
                ov,of=load(z,name);imp=vtk.vtkImplicitPolyDataDistance();imp.SetInput(mesh(ov,of))
                a=u[changed]*[sign,1,1];b=w[changed]*[sign,1,1]
                old=np.array([imp.EvaluateFunction(p) for p in a])
                ds=[np.array([imp.EvaluateFunction(p) for p in a+(b-a)*alpha]) for alpha in (.5,1.)]
                introduced=sum(int(((old>0)&(x<0)).sum()) for x in ds)
                if introduced:raise ValueError('New sampled penetration: '+name)
                checks[name]=dict(min_before_mm=float(old.min()),min_after_mm=float(ds[-1].min()),sampled_new_inside=introduced)
        report['selected']=dict(amplitude_mm=1.,additional_vertices=int(changed.sum()),total_vertices=check_geometry(v,w,f),faces_per_forearm=len(f),max_displacement_mm=float(np.linalg.norm(w-v,axis=1).max()),vertex_sha256=hashlib.sha256(w.tobytes()).hexdigest(),neighbor_screen=checks)
        out.mkdir(exist_ok=False,parents=True)
        np.savez_compressed(out/'forearm_L_candidate.npz',vertices=w,faces=f)
        np.savez_compressed(out/'forearm_R_candidate.npz',vertices=w*[-1,1,1],faces=f[:,[0,2,1]])
        (out/'report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
        return report

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('output',type=Path);a=p.parse_args();print(json.dumps(run(a.source,a.output),indent=2))
