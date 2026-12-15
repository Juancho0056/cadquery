from pathlib import Path
D=Path(__file__).resolve().parent
exec((D/'rebuild_R13_01.py').read_text().split('orig=armor')[0])
from shapely.geometry import LineString
from shapely.ops import polygonize
from scipy.interpolate import BSpline
import matplotlib.tri as mt
from scipy.spatial import cKDTree
A=np.load(D/'R13_01B_Pechera.npz');v=A['vertices'].astype(float);f=A['faces'];N=len(v)//2;s=f[np.all(f<N,axis=1)];p=v[:N][:,[0,2]]
def edges(s):
 e=np.vstack([s[:,[0,1]],s[:,[1,2]],s[:,[2,0]]]);_,ix,ct=np.unique(np.sort(e,axis=1),axis=0,return_index=True,return_counts=True);return e[ix[ct==1]]
border=edges(s);orig=list(polygonize([LineString(p[ee]) for ee in border]))[0]
poly=orig.simplify(.18).buffer(-.22,join_style=2).buffer(-1).buffer(1,quad_segs=4).simplify(.035)
poly=shapely.set_precision(poly,1e-4);assert poly.geom_type=='Polygon'
params=read('R13_01B_Exterior.json');panels=[];lines=[poly.boundary]
for j,pp in enumerate(params['panels']):
 contour=np.array(pp['contour'],float)
 if j==0: contour[:2,1]-=2.0
 q=shapely.set_precision(Polygon(contour).intersection(poly.buffer(-.65)),1e-4);r=shapely.set_precision(q.buffer(-pp['bevel_projected_mm'],join_style=2),1e-4);assert not r.is_empty
 panels.append((q,r,pp['height_mm'],pp['bevel_projected_mm']));lines += [q.boundary,r.boundary]
xmin,zmin,xmax,zmax=poly.bounds
for x in np.arange(np.floor(xmin/.8)*.8,xmax,.8):lines.append(LineString([(x,zmin-1),(x,zmax+1)]))
for z in np.arange(np.floor(zmin/.8)*.8,zmax,.8):lines.append(LineString([(xmin-1,z),(xmax+1,z)]))
network=shapely.union_all(lines,grid_size=1e-4);pts=[];faces=[];lookup={}
def vid(q):
 k=tuple(np.round(q,4))
 if k not in lookup:lookup[k]=len(pts);pts.append(k)
 return lookup[k]
for cell in polygonize(network):
 if not poly.covers(cell.representative_point()):continue
 for t in shapely.get_parts(shapely.constrained_delaunay_triangles(cell)):
  a=np.asarray(t.exterior.coords)[:3];ids=[vid(q) for q in a];cross=np.linalg.det(np.array([a[1]-a[0],a[2]-a[0]]))
  if len(set(ids))!=3 or abs(cross)<1e-13:continue
  faces.append(ids if cross>0 else ids[::-1])
p2=np.asarray(pts);sf=np.asarray(faces);nn=len(p2);print('partition',nn,len(sf),flush=True)
tri=mt.Triangulation(p[:,0],p[:,1],s);interp=mt.LinearTriInterpolator(tri,v[N:,1]);iv=interp(p2[:,0],p2[:,1]);I=np.asarray(iv.filled(np.nan));bad=~np.isfinite(I);dist,idx=cKDTree(p).query(p2[bad]);I[bad]=v[N:,1][idx]; I-=.08;print('fallback',sum(bad),max(dist,default=0),flush=True);assert max(dist,default=0)<.25
knx=params['knots_x_squared'];knz=params['knots_z'];co=np.array(params['coefficients']);bx=BSpline.design_matrix(np.clip((p2[:,0]/32)**2,0,1.1),knx,3).toarray();bz=BSpline.design_matrix(np.clip((p2[:,1]-23)/38,0,1.1),knz,3).toarray();O=(bx[:,:,None]*bz[:,None,:]).reshape(nn,-1)@co
sp=shapely.points(p2);R=np.zeros(nn)
for q,r,h,w in panels:
 d=shapely.distance(sp,q.boundary);height=h*np.clip(np.where(shapely.covers(q,sp),d,0)/w,0,1);height[shapely.covers(r,sp)]=h;R=np.maximum(R,height)
O-=R
a,b=proj((v,f));gz,gx=np.gradient(fill(b),step);fac=ndi.gaussian_filter(np.sqrt(1+gx*gx+gz*gz),2.5);F=RegularGridInterpolator((zs,xs),fac,bounds_error=False,fill_value=None)(p2[:,::-1]);d=shapely.distance(sp,poly.boundary);weight=np.clip(1-d/3,0,1);need=np.maximum(O-I+(1.8+.35*weight)*F,0);
# Smooth reinforcement envelope, independent from local abdominal details.
from scipy.spatial.distance import cdist
active=need>.04
if active.any():
 for start in range(0,nn,500):
  q=p2[start:start+500];O[start:start+len(q)]-=np.max(need[active][None,:]*np.exp(-cdist(q,p2[active])**2/(2*1.3**2)),axis=1)
bd=edges(sf)
from scipy.spatial.distance import cdist
for iteration in range(5):
 V0=np.c_[p2[:,0],O,p2[:,1]];V1=np.c_[p2[:,0],I,p2[:,1]];t0=np.diff(V0[bd],axis=1)[:,0];t1=np.diff(V1[bd],axis=1)[:,0];q=(I-O)[bd].min(1);planar=np.linalg.norm(np.diff(p2[bd],axis=1)[:,0],axis=1);goal=1.85+.15*(p2[bd][:,:,1].mean(1)>55);need=goal*np.maximum(np.linalg.norm(t0,axis=1),np.linalg.norm(t1,axis=1))/planar-q
 active=need>.025
 if not active.any():break
 corr=np.max(np.maximum(need[active],0)[None,:]*np.exp(-cdist(p2,p2[bd].mean(1)[active])**2/(2*1.6**2)),axis=1);O-=np.minimum(corr,.65)*.65
V=np.vstack([np.c_[p2[:,0],O,p2[:,1]],np.c_[p2[:,0],I,p2[:,1]]]);side=np.array([[b,a,a+nn] for a,b in bd]+[[b,a+nn,b+nn] for a,b in bd]);F=np.vstack([sf,sf[:,::-1]+nn,side]);V=V.astype('float32');m=trimesh.Trimesh(V,F,process=False);print('mesh',m.is_watertight,m.is_winding_consistent,len(m.split(only_watertight=False)),m.volume,m.area_faces.min(),flush=True);assert m.is_watertight and m.is_winding_consistent and m.volume>0
np.savez_compressed(D/'R13_01C_Pechera.npz',vertices=V,faces=F.astype('int32'))
def rim(v,bd):
 n=len(v)//2;p=v[:n];i=v[n:];t0=np.diff(p[bd],axis=1)[:,0];t1=np.diff(i[bd],axis=1)[:,0];delta=(i[:,1]-p[:,1])[bd].min(1);l=np.linalg.norm(np.diff(p[bd][:,:,[0,2]],axis=1)[:,0],axis=1);w=delta*l/np.maximum(np.linalg.norm(t0,axis=1),np.linalg.norm(t1,axis=1));return dict(edges=len(bd),min_mm=float(w.min()),p01_mm=float(np.percentile(w,1)),median_mm=float(np.median(w)),below_1_8=int(np.sum(w<1.8)),upper_min_mm=float(w[p[bd][:,:,2].mean(1)>55].min()),method='minimum paired axial gauge perpendicular to both rim edge tangents; not global wall thickness')
report=dict(projected_area_before_mm2=orig.area,projected_area_after_mm2=poly.area,rim_before=rim(v,border),rim_after=rim(V,bd),interior_nearest_fallback_count=int(sum(bad)),interior_max_fallback_distance_mm=float(max(dist,default=0)),outline=list(poly.exterior.coords),panels=[dict(contour=list(q.exterior.coords)[:-1],inset=list(r.exterior.coords)[:-1],height_mm=h,bevel_projected_mm=w) for q,r,h,w in panels]);print('rim',report['rim_before'],report['rim_after'],flush=True)
(D/'R13_01C_Perimetro.json').write_text(json.dumps(report,indent=2));params['panels']=report['panels'];(D/'R13_01C_Exterior.json').write_text(json.dumps(params,indent=2))
