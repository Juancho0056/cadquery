from pathlib import Path
import numpy as np, json, shapely, trimesh
from shapely.geometry import Polygon
D=Path(__file__).resolve().parent
exec((D/'rebuild_R13_01H.py').read_text().split('# Explicit miter corners.')[0])
P=json.loads((D/'R13_01H_Parameters.json').read_text()); R=json.loads((D/'R13_01H_Report.json').read_text()); a=np.load(D/'R13_01H_Pechera.npz');v=a['vertices'].astype(float);f=a['faces'];m=trimesh.Trimesh(v,f,process=False)
q=np.c_[30*np.arctan2(v[:,0],-v[:,1]),v[:,2]]; qp=q[f].mean(1);sp=shapely.points(qp);r=np.linalg.norm(v[:,:2],axis=1);pr=np.array(P['outer_coefficients']); ic=np.array(P['inner_coefficients']);
patches=[(None,0,None,None,'Base')];
for s in P['panels']:
 aa=np.array(s['contour']);bb=np.array(s['inset']);h=s['height_mm'];w=s['bevel_parameter_mm'];patches.append((Polygon(bb),h,None,None,s['name']+'_top'))
 for i in range(len(aa)):
  j=(i+1)%len(aa);e=aa[j]-aa[i];n=np.array([-e[1],e[0]])/np.linalg.norm(e);patches.append((Polygon([aa[i],aa[j],bb[j],bb[i]]),h,aa[i],n/w,s['name']+'_bevel_'+str(i)))
lab=np.zeros(len(f),int)
for i,(poly,*_) in enumerate(patches[1:],1):lab[shapely.covers(poly,sp)]=i
loops=np.zeros((len(f),3,3),np.float32);kinds=np.full(len(f),-1,dtype=np.int32)
def analytic(p,k):
 _,h,o,n,_=patches[k];return surface(p,np.full(len(p),h) if o is None else h*((p-o)@n))
for k in range(len(patches)):
 ids=np.flatnonzero(lab==k);qf=q[f[ids]].reshape(-1,2);xyz=analytic(qf,k).reshape(-1,3,3);err=np.linalg.norm(xyz-v[f[ids]],axis=2).max(1);ok=err<.035
 du=analytic(qf+[.001,0],k)-analytic(qf-[.001,0],k);dz=analytic(qf+[0,.001],k)-analytic(qf-[0,.001],k);n=np.cross(du,dz);n/=np.linalg.norm(n,axis=1)[:,None];n=n.reshape(-1,3,3);dot=np.sum(n*m.face_normals[ids,None,:],axis=2).min(1);ok&=dot>.45;loops[ids[ok]]=n[ok];kinds[ids[ok]]=k
# Inner mathematical surface, not magnet seats or support cap.
ids=np.flatnonzero(kinds<0);qf=q[f[ids]].reshape(-1,2);xyz=point(qf,ic).reshape(-1,3,3);err=np.linalg.norm(xyz-v[f[ids]],axis=2).max(1);n=-normals(qf,ic).reshape(-1,3,3);ok=(err<.035)&(np.sum(n*m.face_normals[ids,None,:],axis=2).min(1)>.65);loops[ids[ok]]=n[ok];kinds[ids[ok]]=1000
np.savez_compressed(D/'R13_01H_Normales.npz',loops=loops.reshape(-1,3),patch=kinds)
up=np.array(R['support']['normal']);support=np.abs(v@up-R['support']['plane'])<1e-5
out=np.unique(f[(kinds>=0)&(kinds<1000)]);inn=np.unique(f[kinds==1000]);rim=np.unique(f[kinds<0]);groups={'Exterior':out,'Interior':inn,'Perimetro':rim,'Plano_apoyo':np.flatnonzero(support)}
for s in R['seats']:
 c=np.array(s['center']);n=np.array(s['normal']);d=v-c;ax=d@n;rr=np.linalg.norm(d-ax[:,None]*n,axis=1);groups['Alojamiento_'+s['name']]=np.flatnonzero((rr<4.8)&(ax>1.9)&(ax<5.4))
for s in P['panels']:
 ids=[i for i,p in enumerate(patches) if p[4].startswith(s['name']+'_')];groups[s['name']]=np.unique(f[np.isin(kinds,ids)])
np.savez_compressed(D/'R13_01H_Grupos.npz',**groups)
R['relief_validation']={'explicit_bevel_facets':sum(s['bevel_faces'] for s in P['panels']),'hexagon_bevel_facets':P['panels'][0]['bevel_faces'],'max_shared_height_disagreement_mm':P['max_shared_height_disagreement_mm'],'analytic_normal_faces_exterior':int(((kinds>=0)&(kinds<1000)).sum()),'analytic_normal_faces_interior':int((kinds==1000).sum()),'unclassified_faces_default_shading':int((kinds<0).sum())};R['limitations']=['Projection based fit and sampled magnet seats; no global thickness, self-intersection or mounting trajectory certification','No Blender or Bambu Studio runtime or physical print','Original G perimeter retained; no new bevel on complete perimeter. Support planar cut retained.','Decorative components are editable sources, not automatically regenerated. Analytic custom normals are optional runtime shading; geometry independent.','Small triangles remain after triangulation and Boolean operations; not degenerate at measured tolerance.'];(D/'R13_01H_Report.json').write_text(json.dumps(R,indent=2));print(R['relief_validation'])
