"""Experimental R13.04U outer reinforcement on +Y face; leaves seats and wrist fixed."""
import numpy as np, zipfile, io, json, hashlib, argparse, vtk
from pathlib import Path
from audit_arm_thickness import audit,mesh,SOURCE
def smooth(t):
    t=np.clip(t,0,1);return t*t*(3-2*t)
def window(t,a,b,c,d):return smooth((t-a)/(b-a))*smooth((d-t)/(d-c))
def displacement(v):
    x,y,z=v.T;return 1.0*window(x,-52,-49,-37,-34)*window(z,36,39,46,49)*smooth((y-9.7)/1.5)
def load(z,n):
    with np.load(io.BytesIO(z.read(n)),allow_pickle=False) as a:return a['vertices'],a['faces']
def metrics(p,n,t,ok):
    a=ok&(p[:,1]>9.7)&(p[:,2]>36)&(p[:,2]<49)&(n[:,1]>.7)&(p[:,0]>-52)&(p[:,0]<-34);w=t[a];return {'valid':int(a.sum()),'p05_mm':float(np.quantile(w,.05)),'median_mm':float(np.median(w)),'below_0_8_fraction':float(np.mean(w<.8)),'below_1_2_fraction':float(np.mean(w<1.2))}
def run(source,out):
    with source.open('rb') as f:
        if hashlib.file_digest(f,'sha256').hexdigest()!=SOURCE:raise ValueError('Wrong source')
    with zipfile.ZipFile(source) as z:
        v,f=load(z,'R13_04R_Antebrazo_L.npz');rv,rf=load(z,'R13_04S_Antebrazo_R.npz')
        if not (np.array_equal(v*[-1,1,1],rv) and np.array_equal(f[:,[0,2,1]],rf)):raise ValueError('Not symmetric')
        delta=displacement(v);w=v.copy();w[:,1]+=delta;changed=delta>0
        tri=v[f];t2=w[f];a=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]);b=np.cross(t2[:,1]-t2[:,0],t2[:,2]-t2[:,0]);affected=np.any(changed[f],axis=1)
        if not np.all(np.einsum('ij,ij->i',a[affected],b[affected])>0):raise ValueError('Face inversion')
        for c in [[-44.5,-7.5,38.5],[-58.45,-.5,35.5]]:
            if np.any(changed&(np.linalg.norm(v-c,axis=1)<5.5)):raise ValueError('Moved seat')
        if np.any(changed&(v[:,2]<35)):raise ValueError('Moved wrist region')
        checks={}
        for side,oldv,newv in [('L',v,w),('R',rv,w*[-1,1,1])]:
            for name in [f'R13_04R_Hombrera_{side}.npz',f'R13_04M_Union_{side}.npz',f'R13_04M_Mano_{side}.npz']:
                ov,of=load(z,name);imp=vtk.vtkImplicitPolyDataDistance();imp.SetInput(mesh(ov,of));old=np.array([imp.EvaluateFunction(p) for p in oldv[changed]])
                ds=[np.array([imp.EvaluateFunction(p) for p in oldv[changed]+(newv[changed]-oldv[changed])*alpha]) for alpha in [.5,1.]]
                introduced=int(sum(np.sum((old>0)&(x<0)) for x in ds));checks[name]={'sampled_new_inside':introduced,'min_before_mm':float(old.min()),'min_after_mm':float(ds[-1].min())}
                if introduced:raise ValueError('New sampled penetration')
        pa,na,ta,oka,_=audit(v,f);pb,nb,tb,okb,_=audit(w,f);before=metrics(pa,na,ta,oka);after=metrics(pb,nb,tb,okb)
        if not (after['below_0_8_fraction']<before['below_0_8_fraction'] and after['p05_mm']>before['p05_mm']):raise ValueError('No measured improvement')
        out.mkdir(exist_ok=False,parents=True);asset=out/'forearm_L_candidate.npz';np.savez_compressed(asset,vertices=w,faces=f);np.savez_compressed(out/'forearm_R_candidate.npz',vertices=w*[-1,1,1],faces=f[:,[0,2,1]])
        report={'status':'local experimental external reinforcement; not print approved','source':SOURCE,'max_displacement_mm':float(delta.max()),'changed_vertices':int(changed.sum()),'faces':len(f),'before':before,'after':after,'adjacent_mesh_screen':checks,'protected_seat_and_wrist_vertices_moved':0,'affected_face_orientation_failures':0,'asset_sha256':hashlib.sha256(asset.read_bytes()).hexdigest()}
        (out/'report.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('out',type=Path);a=p.parse_args();run(a.source,a.out)
