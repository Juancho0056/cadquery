#!/usr/bin/env python3
"""Experimental opposing-surface reinforcement with conservative rejection gates."""
import argparse, hashlib, json, zipfile
from pathlib import Path
import numpy as np
import vtk
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix, diags
from audit_arm_thickness import audit, mesh, SOURCE
from reinforce_forearms import displacement, smooth, load
from reinforce_forearms_v import opposite, CENTERS
from screen_medial_forearm import body, medial, independent, paired

def graph(f,n):
    e=np.unique(np.sort(np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),axis=1),axis=0)
    g=coo_matrix((np.ones(len(e)*2),(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),shape=(n,n)).tocsr()
    return diags(1/np.maximum(np.asarray(g.sum(1)).ravel(),1))@g

def normals(v,f):
    return np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]])

def intersections(v,f,ids):
    m=mesh(v,f);loc=vtk.vtkStaticCellLocator();loc.SetDataSet(m);loc.BuildLocator()
    cells=vtk.vtkIdList();tri=v[f];lo=tri.min(1);hi=tri.max(1);pairs=set();count=0
    for i in ids:
        loc.FindCellsWithinBounds(np.column_stack([lo[i],hi[i]]).ravel(),cells)
        j=np.array([cells.GetId(k) for k in range(cells.GetNumberOfIds())],dtype=int)
        j=j[(j!=i)&np.all(lo[j]<=hi[i],axis=1)&np.all(hi[j]>=lo[i],axis=1)]
        j=j[~np.any(np.isin(f[j],f[i]),axis=1)];count+=len(j)
        for k in j:
            if vtk.vtkTriangle.TrianglesIntersect(*tri[i],*tri[k]):
                pairs.add(tuple(sorted((int(i),int(k)))))
    return pairs,count

def neighbors(z):
    for side,sign in [('L',1),('R',-1)]:
        for name in ['Body_upper','Hand_'+side,'R13_04M_Union_'+side,'R13_04M_Mano_'+side,'R13_04R_Hombrera_'+side]:
            ov,of=body(z,name) if name in ['Body_upper','Hand_'+side] else load(z,name+'.npz')
            imp=vtk.vtkImplicitPolyDataDistance();imp.SetInput(mesh(ov,of))
            yield side,sign,name,imp

def distances(imp,v,sign):
    return np.array([imp.EvaluateFunction(p) for p in v*[sign,1,1]])

def adapt(v,f,orig,d,g):
    n0=normals(v,f);no=normals(orig,f);history=[]
    for _ in range(30):
        w=v.copy();w[:,0]-=d;n1=normals(w,f)
        bad=np.any(d[f]>0,axis=1)&((np.einsum('ij,ij->i',n0,n1)<=0)|(np.einsum('ij,ij->i',no,n1)<=0))
        history.append(int(bad.sum()))
        if not bad.any():return w,history
        damp=np.zeros(len(v));damp[np.unique(f[bad])]=1
        for _ in range(4):damp=np.maximum(damp,.8*(g@damp))
        d*=1-.65*damp
    raise ValueError('Orientation screen failed')

def run(source,out):
    with source.open('rb') as fp:
        if hashlib.file_digest(fp,'sha256').hexdigest()!=SOURCE:raise ValueError('Wrong source')
    with zipfile.ZipFile(source) as z:
        orig,f=load(z,'R13_04R_Antebrazo_L.npz');rv,rf=load(z,'R13_04S_Antebrazo_R.npz')
        if not(np.array_equal(orig*[-1,1,1],rv) and np.array_equal(f[:,[0,2,1]],rf)):raise ValueError('Mirror mismatch')
        v=orig.copy();v[:,1]+=displacement(orig);v[:,1]-=opposite(orig)
        p,n,t,ok,_=audit(v,f);sel=ok&(t<.8)&medial(p,n)
        q=p[sel]-n[sel]*t[sel,None];dist,_=cKDTree(q).query(v)
        norm=normals(v,f);norm/=np.maximum(np.linalg.norm(norm,axis=1)[:,None],1e-30)
        vn=np.zeros_like(v);np.add.at(vn,f.ravel(),np.repeat(norm,3,axis=0));vn/=np.maximum(np.linalg.norm(vn,axis=1)[:,None],1e-30)
        protect=np.minimum(*[np.linalg.norm(orig-c,axis=1) for c in CENTERS])
        mask=smooth((-vn[:,0]-.3)/.5)*smooth((v[:,2]-35)/1.5)*smooth((protect-5.5)/2)
        g=graph(f,len(v));trials=[];base=independent(v,f)
        for rad in [1.2,2.]:
            weight=smooth(1-dist/rad)*mask
            for _ in range(12):weight=(.5*weight+.5*(g@weight))*mask
            for amp in [.4,.8,1.2]:
                d=amp*weight;w=v.copy();w[:,0]-=d
                affected=np.any((d>1e-10)[f],axis=1)
                bad=int((np.einsum('ij,ij->i',normals(v,f)[affected],normals(w,f)[affected])<=0).sum())
                trials.append(dict(radius_mm=rad,amplitude_mm=amp,orientation_failures=bad,stats=independent(w,f)))
                if rad==2. and amp==.8:delta=v[:,0]-w[:,0]
        variants=[]
        for guard in (False,True):
            d=delta.copy()
            if guard:
                idx=np.flatnonzero(d>0);limits=np.full(len(idx),np.inf)
                for side,sign,name,imp in neighbors(z):
                    limits=np.minimum(limits,distances(imp,v[idx],sign))
                d[idx]=np.minimum(d[idx],np.maximum(0,limits-.12)*.8)
            w,history=adapt(v,f,orig,d,g)
            changed=np.any(w!=v,axis=1)
            if np.any(changed&((orig[:,2]<35)|(protect<5.5))):raise ValueError('Moved protected geometry')
            ids=np.flatnonzero(np.any(changed[f],axis=1));b,bc=intersections(v,f,ids);a,ac=intersections(w,f,ids)
            checks=[]
            for side,sign,name,imp in neighbors(z):
                d0=distances(imp,v[changed],sign);d1=distances(imp,w[changed],sign)
                checks.append(dict(side=side,name=name,min_before_mm=float(d0.min()),min_after_mm=float(d1.min()),new_inside=int(((d0>0)&(d1<0)).sum())))
            result=independent(w,f);comparison=paired(v,f,[w])[0]
            variants.append(dict(guard=guard,changed_vertices=int(changed.sum()),max_displacement_mm=float(np.linalg.norm(w-v,axis=1).max()),orientation_history=history,affected_faces=len(ids),intersection_tests_before=bc,intersection_tests_after=ac,new_nonadjacent_pairs=len(a-b),neighbors=checks,stats=result,paired=comparison,vertex_sha256=hashlib.sha256(w.tobytes()).hexdigest(),screen_pass=False))
        report=dict(status='REJECTED; V retained; no geometry exported',source_sha256=SOURCE,critical_pairs=len(q),baseline=base,trials=trials,variants=variants)
    out.mkdir(parents=True,exist_ok=False);(out/'report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    return report
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('output',type=Path);a=p.parse_args();print(json.dumps(run(a.source,a.output),indent=2))
