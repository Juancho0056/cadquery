from pathlib import Path
D=Path(__file__).resolve().parent
exec((D/'rebuild_R13_01.py').read_text().split('orig=armor')[0])
from shapely.geometry import LineString
from shapely.ops import polygonize
from shapely.affinity import scale
from scipy.interpolate import RectBivariateSpline
from scipy.spatial import cKDTree
import matplotlib.tri as mt
A=np.load(D/'R13_01C_Pechera.npz');v=A['vertices'].astype(float);f=A['faces'];N=len(v)//2;s=f[np.all(f<N,axis=1)];I=v[N:];p0=I[:,[0,2]]
def param(v):return np.c_[30*np.arctan2(v[:,0],-v[:,1]),v[:,2]]
poses_saved=p; p=param(I)
def edges(s):
 e=np.vstack([s[:,[0,1]],s[:,[1,2]],s[:,[2,0]]]);_,ix,ct=np.unique(np.sort(e,axis=1),axis=0,return_index=True,return_counts=True);return e[ix[ct==1]]
bd=edges(s);orig=list(polygonize([LineString(p[e]) for e in bd]))[0]
right=[(0,53.8),(3.3,53.8),(6,52.8),(10,55.2),(14,55.7),(22,57.5),(29,57.8),(32.7,55.1),(33.2,51.3),(31,48.6),(32,46.5),(29.2,43.1),(29.8,41.1),(26.4,37.8),(27,35.7),(21,32.2),(19.6,26.6),(13,24.8),(0,24.6)]
poly=Polygon(right+[(-u,z) for u,z in right[-2:0:-1]]).buffer(-.8,join_style=2).buffer(.8,quad_segs=5).simplify(.035)
poly=shapely.set_precision(poly,1e-4);assert poly.geom_type=='Polygon'
# Actual body radial envelope in (arc parameter, z). A smooth conservative envelope avoids imprinting details.
B=body('Body_upper');L=body('Body_lower');h=.2;u0=-45.;zz0=18.;nu=451;nzz=251;us=u0+np.arange(nu)*h;zz=zz0+np.arange(nzz)*h;U,ZZ=np.meshgrid(us,zz)
def radproj(M):
 vv,ff=M;uv=param(vv);rv=np.linalg.norm(vv[:,:2],axis=1);xyz=np.c_[uv[:,0],rv,uv[:,1]];ff=ff[np.ptp(uv[ff,0],axis=1)<50];return raster(xyz,ff,u0,zz0,h,nu,nzz)[1]
from scipy.optimize import minimize, LinearConstraint
raw=np.maximum(radproj(B),radproj(L));q=np.c_[U.ravel(),ZZ.ravel()];r=raw.ravel();sel=np.isfinite(r)&shapely.covers(poly,shapely.points(q));q=q[sel][::3];r=r[sel][::3]
terms=[(i,j) for i in range(0,7,2) for j in range(5) if i+j<=6]
def design(q):
 x=q[:,0]/34;y=(q[:,1]-42)/18;return np.stack([x**i*y**j for i,j in terms],axis=1)
def fit(q,r,limit,extra=None,req=None):
 M=design(q);Q=M if extra is None else np.vstack([M,design(extra)]);b=limit if req is None else np.r_[limit,req];c=np.linalg.lstsq(M,r,rcond=None)[0]
 res=minimize(lambda c:np.mean((M@c-r)**2),c,jac=lambda c:2*M.T@(M@c-r)/len(r),constraints=[LinearConstraint(Q,b,np.inf)],method='SLSQP',options={'maxiter':100,'ftol':1e-9});print('analytic fit',res.success,float((Q@res.x-b).min()),flush=True);assert (Q@res.x-b).min()>-.01;return res.x
ic=fit(q,r+.6,r+.55)
def point(q,c=ic):
 a=q[:,0]/30;r=design(q)@c;return np.c_[r*np.sin(a),-r*np.cos(a),q[:,1]]
def normals(q,c=ic):
 du=(point(q+[.01,0],c)-point(q-[.01,0],c))/.02;dz=(point(q+[0,.01],c)-point(q-[0,.01],c))/.02;n=np.cross(du,dz);return n/np.linalg.norm(n,axis=1)[:,None]
rad=np.c_[np.sin(q[:,0]/30),-np.cos(q[:,0]/30),np.zeros(len(q))];dist=shapely.distance(shapely.points(q),poly.boundary);gauge=2.15+.35*np.clip(1-dist/2,0,1);target=design(q)@ic+gauge/(normals(q)*rad).sum(1)
seats=read('R13_01C_Report.json')['seats'];eq=[];req=[]
for s in seats:
 c=np.array(s['center']);ax=np.array(s['normal']);d=grid(4.7);pos=c+np.c_[d,np.full(len(d),6.5)]@frame(ax).T;eq.append(param(pos));req.append(np.linalg.norm(pos[:,:2],axis=1)+.1)
oc=fit(q,target,target,np.vstack(eq),np.hstack(req))
# Remap original decorative contours into the cylindrical surface coordinates; keep their outlines explicit.
panels=[];lines=[poly.boundary]
for s in read('R13_01E_Parameters.json')['panels']:
 q0=shapely.set_precision(Polygon(s['contour']).intersection(poly.buffer(-.85)),1e-4);r0=shapely.set_precision(q0.buffer(-s['bevel_parameter_mm'],join_style=2,mitre_limit=2),1e-4);assert q0.geom_type==r0.geom_type=='Polygon';panels.append((q0,r0,s['height_mm']));lines.extend([q0.boundary,r0.boundary])
xmin,zmin,xmax,zmax=poly.bounds
for x in np.arange(np.floor(xmin/.85)*.85,xmax,.85):lines.append(LineString([(x,zmin-1),(x,zmax+1)]))
for z in np.arange(np.floor(zmin/.85)*.85,zmax,.85):lines.append(LineString([(xmin-1,z),(xmax+1,z)]))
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
p2=np.asarray(pts);sf=np.asarray(faces);nn=len(p2);bd=edges(sf);inside=point(p2);n=normals(p2);sp=shapely.points(p2);dist=shapely.distance(sp,poly.boundary);relief=np.zeros(nn)
for q,r,hh in panels:
 d=shapely.distance(sp,q.boundary);di=shapely.distance(sp,r.boundary);a=hh*np.where(shapely.covers(q.buffer(.00015),sp),d/np.maximum(d+di,1e-10),0);a[shapely.covers(r.buffer(.00015),sp)]=hh;a[d<.00015]=0;relief=np.maximum(relief,a)
base=np.linalg.norm(point(p2,oc)-inside,axis=1);thick=base+relief
outside=point(p2,oc);rad2=np.c_[np.sin(p2[:,0]/30),-np.cos(p2[:,0]/30),np.zeros(nn)];outside+=rad2*(relief/(normals(p2,oc)*rad2).sum(1))[:,None]
V=np.vstack([outside,inside]);side=np.array([[b,a,a+nn] for a,b in bd]+[[b,a+nn,b+nn] for a,b in bd]);F=np.vstack([sf,sf[:,::-1]+nn,side]);m=trimesh.Trimesh(V,F,process=False)
print('mesh',len(V),len(F),m.is_watertight,m.is_winding_consistent,m.volume,m.area_faces.min(),flush=True)
np.savez_compressed(D/'R13_01G_Carcasa.npz',vertices=V.astype('float32'),faces=F.astype('int32'),parameter=p2,thickness=thick,base_thickness=base,normal=n,relief=relief)
a,b=proj((V,F));bl,_=proj(B);ll,_=proj(L);bl=np.minimum(bl,ll);mask=np.isfinite(a)&np.isfinite(bl);g=bl[mask]-b[mask];print('body gap',len(g),np.percentile(g,[0,1,50,99,100]),sum(g<0),flush=True)
for seat in seats:
 c=np.array(seat['center']);ax=np.array(seat['normal']);q=grid(4.7);rad=np.linalg.norm(q,axis=1);hh=rays((V,F),c,ax,q);inn=np.array([x[0] if len(x) else np.nan for x in hh]);out=np.array([x[-1] if len(x) else np.nan for x in hh]);print(seat['name'],'coverage',sum(np.isfinite(out)),'inner max',np.nanmax(inn),'outer reserve',np.nanmin(out[rad<=3.4])-seat['floor_mm'],'base',np.nanmin(out)-seat['base_mm'],'hits',np.unique([len(x) for x in hh],return_counts=True),flush=True)
p=poses_saved
for ident,file in [('P01_01','R12C19J4_Casco.npz'),('P01_02','R12C19J3_Mascara.npz'),('P05_01','R12C20D_Correa.npz'),('P06_05','R12C20EF_P06_05.npz'),('P06_06','R12C20EF_P06_06.npz')]:
 c,e=proj(armor(ident,file));it=np.minimum(b,e)-np.maximum(a,c);print(ident,np.sum(it>0),max(0,np.max(it)),flush=True)
print('normal gauge',np.percentile(thick,[0,10,50,90,100]),'rim',np.percentile(thick[bd],[0,50,100]),'domain',poly.area/orig.area,flush=True)
(D/'R13_01G_Parameters.json').write_text(json.dumps(dict(outline=list(poly.exterior.coords),panel_contours=[list(q.exterior.coords) for q,r,hh in panels],parameter='u=30*atan2(x,-y), z',rim_target_mm=2.5,wall_target_mm=2.15,inner_coefficients=ic.tolist(),outer_coefficients=oc.tolist(),polynomial_terms=terms),indent=2))
