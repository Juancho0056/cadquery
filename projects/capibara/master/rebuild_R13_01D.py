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
poly=orig.simplify(.18).intersection(scale(orig.simplify(.18),xfact=-1,origin=(0,0))).intersection(box(-34,20,34,65)).buffer(-1.5).buffer(1.5,quad_segs=5).simplify(.05)
poly=shapely.set_precision(poly,1e-4);assert poly.geom_type=='Polygon'
# Actual body radial envelope in (arc parameter, z). A smooth conservative envelope avoids imprinting details.
B=body('Body_upper');L=body('Body_lower');h=.2;u0=-45.;zz0=18.;nu=451;nzz=251;us=u0+np.arange(nu)*h;zz=zz0+np.arange(nzz)*h;U,ZZ=np.meshgrid(us,zz)
def radproj(M):
 vv,ff=M;uv=param(vv);rv=np.linalg.norm(vv[:,:2],axis=1);xyz=np.c_[uv[:,0],rv,uv[:,1]];ff=ff[np.ptp(uv[ff,0],axis=1)<50];return raster(xyz,ff,u0,zz0,h,nu,nzz)[1]
raw=np.maximum(radproj(B),radproj(L));valid=np.isfinite(raw);raw=fill(raw);smooth=ndi.gaussian_filter(raw,6);# add only broad positive envelope, not the exact abdomen profile
# conservative radial gap; local Gaussian max-envelope around high features.
need=np.maximum(raw+.55-smooth,0);cor=ndi.gaussian_filter(ndi.maximum_filter(need,size=17),3);R=smooth+cor+.12
spl=RectBivariateSpline(zz,us,R,kx=3,ky=3)
def point(q):
 u,z=q[:,0],q[:,1];r=spl.ev(z,u);a=u/30;return np.c_[r*np.sin(a),-r*np.cos(a),z]
def normals(q):
 u,z=q[:,0],q[:,1];a=u/30;r=spl.ev(z,u);ru=spl.ev(z,u,dy=1);rz=spl.ev(z,u,dx=1);du=np.c_[ru*np.sin(a)+r/30*np.cos(a),-ru*np.cos(a)+r/30*np.sin(a),np.zeros(len(a))];dz=np.c_[rz*np.sin(a),-rz*np.cos(a),np.ones(len(a))];n=np.cross(du,dz);return n/np.linalg.norm(n,axis=1)[:,None]
# Remap original decorative contours into the cylindrical surface coordinates; keep their outlines explicit.
tri=mt.Triangulation(p0[:,0],p0[:,1],s);interp=mt.LinearTriInterpolator(tri,p[:,0]);params=read('R13_01C_Exterior.json');panels=[];lines=[poly.boundary]
for pp in params['panels']:
 contour=np.array(pp['contour']);# subdivide long edges for curved mapping
 samples=[]
 for a,b in zip(contour,np.roll(contour,-1,axis=0)):
  k=max(1,int(np.ceil(np.linalg.norm(b-a)/.8)));samples.extend(a+(b-a)*t/k for t in range(k))
 samples=np.array(samples);u=np.asarray(interp(samples[:,0],samples[:,1]).filled(np.nan));bad=~np.isfinite(u);_,ii=cKDTree(p0).query(samples[bad]);u[bad]=p[ii,0]
 q=Polygon(np.c_[u,samples[:,1]]).buffer(0).simplify(.12).intersection(poly.buffer(-1.0));q=shapely.set_precision(q,1e-4);r=shapely.set_precision(q.buffer(-.65,join_style=2),1e-4)
 if q.geom_type!='Polygon' or r.is_empty:continue
 panels.append((q,r,pp['height_mm']));lines.extend([q.boundary,r.boundary])
xmin,zmin,xmax,zmax=poly.bounds
for x in np.arange(np.floor(xmin/.9)*.9,xmax,.9):lines.append(LineString([(x,zmin-1),(x,zmax+1)]))
for z in np.arange(np.floor(zmin/.9)*.9,zmax,.9):lines.append(LineString([(xmin-1,z),(xmax+1,z)]))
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
 d=shapely.distance(sp,q.boundary);a=hh*np.clip(np.where(shapely.covers(q,sp),d,0)/.65,0,1);a[shapely.covers(r,sp)]=hh;relief=np.maximum(relief,a)
# broad reinforcement under magnets, controlled by their footprint on the inner surface.
seats=read('R13_01C_Report.json')['seats'];base=2.05+.35*np.clip(1-dist/3,0,1)
# Continuous reinforced band, not two circular bosses on the exterior.
# Smooth z transition, tapered in the wrap direction.
def ss(a):
 a=np.clip(a,0,1);return a*a*(3-2*a)
u,z=p2.T
band=ss((z-34)/6)*ss((56-z)/7)*ss((25-np.abs(u))/9)
base=np.maximum(base,2.05+2.45*band)
thick=base+relief
outside=inside+thick[:,None]*n
V=np.vstack([outside,inside]);side=np.array([[b,a,a+nn] for a,b in bd]+[[b,a+nn,b+nn] for a,b in bd]);F=np.vstack([sf,sf[:,::-1]+nn,side]);m=trimesh.Trimesh(V,F,process=False)
print('mesh',len(V),len(F),m.is_watertight,m.is_winding_consistent,m.volume,m.area_faces.min(),flush=True)
np.savez_compressed(D/'R13_01D_Carcasa.npz',vertices=V.astype('float32'),faces=F.astype('int32'),parameter=p2,thickness=thick,base_thickness=base,normal=n,relief=relief)
a,b=proj((V,F));bl,_=proj(B);ll,_=proj(L);bl=np.minimum(bl,ll);mask=np.isfinite(a)&np.isfinite(bl);g=bl[mask]-b[mask];print('body gap',len(g),np.percentile(g,[0,1,50,99,100]),sum(g<0),flush=True)
for seat in seats:
 c=np.array(seat['center']);ax=np.array(seat['normal']);q=grid(4.7);rad=np.linalg.norm(q,axis=1);hh=rays((V,F),c,ax,q);inn=np.array([x[0] if len(x) else np.nan for x in hh]);out=np.array([x[-1] if len(x) else np.nan for x in hh]);print(seat['name'],'coverage',sum(np.isfinite(out)),'inner max',np.nanmax(inn),'outer reserve',np.nanmin(out[rad<=3.4])-seat['floor_mm'],'base',np.nanmin(out)-seat['base_mm'],'hits',np.unique([len(x) for x in hh],return_counts=True),flush=True)
p=poses_saved
for ident,file in [('P01_01','R12C19J4_Casco.npz'),('P01_02','R12C19J3_Mascara.npz'),('P05_01','R12C20D_Correa.npz'),('P06_05','R12C20EF_P06_05.npz'),('P06_06','R12C20EF_P06_06.npz')]:
 c,e=proj(armor(ident,file));it=np.minimum(b,e)-np.maximum(a,c);print(ident,np.sum(it>0),max(0,np.max(it)),flush=True)
print('normal gauge',np.percentile(thick,[0,10,50,90,100]),'rim',np.percentile(thick[bd],[0,50,100]),'domain',poly.area/orig.area,flush=True)
(D/'R13_01D_Parameters.json').write_text(json.dumps(dict(outline=list(poly.exterior.coords),panel_contours=[list(q.exterior.coords) for q,r,hh in panels],parameter='u=30*atan2(x,-y), z',rim_target_mm=2.4,wall_target_mm=2.05),indent=2))
