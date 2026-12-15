from pathlib import Path
D=Path(__file__).resolve().parent
exec((D/'rebuild_R13_01.py').read_text().split('orig=armor')[0])
from scipy.spatial import Delaunay,cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.interpolate import RBFInterpolator
import hashlib
s=np.load(D/'R13_02B_Pechera.npz');v=s['vertices'].astype(float);f=s['faces'];m=trimesh.Trimesh(v,f,process=False);t=v[f];c=t.mean(1);n=m.face_normals
# Selection guided by original geometry, no new outline imposed.
poly=Polygon([(-4.35,53.25),(3.3,53.25),(7.65,46.1),(3.3,38.9),(-4.35,38.9),(-8.55,46.1)])
seed=-36.3+.30*(c[:,2]-46)+.021*(c[:,2]-46)**2
sel=shapely.contains(poly.buffer(-.15),shapely.points(c[:,0],c[:,2]))&(n[:,1]<-.35)&(abs(c[:,1]-seed)<1.3)
adj=m.face_adjacency;adj=adj[sel[adj].all(1)];G=coo_matrix((np.ones(len(adj)),(adj[:,0],adj[:,1])),shape=(len(f),len(f))).tocsr();_,lab=connected_components(G,directed=False);ids=np.flatnonzero(sel);labels,cnt=np.unique(lab[ids],return_counts=True);ii=ids[lab[ids]==labels[cnt.argmax()]];ff=f[ii]
def border_edges(ff):
 ed=np.vstack([ff[:,[0,1]],ff[:,[1,2]],ff[:,[2,0]]]);_,ix,ct=np.unique(np.sort(ed,axis=1),axis=0,return_index=True,return_counts=True);return ed[ix[ct==1]]
border=border_edges(ff);d=dict(border);b=[int(border[0,0])];x=d[b[0]]
while x!=b[0] and len(b)<=len(border):b.append(int(x));x=d[x]
assert len(b)==len(border); b=np.array(b);xy=v[b][:,[0,2]];p=Polygon(xy);assert p.is_valid
# Use smooth reference fitted to real visible face, robustly and uniformly sampled.
xx=np.arange(-10,10,.075);zz=np.arange(37,55,.075);lo,hi=raster(v,f,xx[0],zz[0],.075,len(xx),len(zz));XX,ZZ=np.meshgrid(xx,zz);mask=shapely.contains_xy(p.buffer(-.6),XX,ZZ)&np.isfinite(lo)
def terms(x,z):
 x=(x+.5)/7;z=(z-46)/7;return np.stack([np.ones_like(x),z,z*z,z**3,z**4,x*x,x*x*z,x*x*z*z,x**4],axis=-1)
A=terms(XX[mask],ZZ[mask]);obs=lo[mask];w=np.ones(len(obs))
for _ in range(8):coef=np.linalg.lstsq(A*w[:,None],obs*w,rcond=None)[0];w=np.sqrt(np.minimum(1,.015/np.maximum(abs(A@coef-obs),1e-9)))
# Keep boundary exactly. Regular interior samples, CDT or verified ordinary Delaunay.
# Delaunay candidate: all explicit edge constraints must be present before accepting.
for spacing in [.32]:
 gx,gz=np.meshgrid(np.arange(-9,8,spacing),np.arange(38,54,spacing));g=np.c_[gx.ravel(),gz.ravel()];g=g[shapely.contains(p.buffer(-.18),shapely.points(g))];pts=np.vstack([xy,g]);tri=Delaunay(pts).simplices;tri=tri[shapely.covers(p.buffer(1e-7),shapely.polygons(pts[tri]))];e=border_edges(tri);expected={tuple(sorted((j,(j+1)%len(b)))) for j in range(len(b))};actual={tuple(sorted(x)) for x in e};print('try',spacing,len(g),len(tri),'edges',len(actual),len(expected),'missing',len(expected-actual),flush=True)
 if expected==actual:break
else:
 # Constrained triangulation preserving actual contour; refine with triangle centroids, avoiding edge splits.
 pts=xy.tolist();idx={tuple(q):i for i,q in enumerate(xy)};tri=[]
 for q in shapely.get_parts(shapely.constrained_delaunay_triangles(p)):
  q=np.asarray(q.exterior.coords)[:3];tri.append([idx[tuple(a)] for a in q])
 # Insert grid points into containing triangle (avoid points too close to existing edges).
 for q in g:
  tt=np.asarray(tri);a=np.asarray(pts)[tt];dv=a[:,1]-a[:,0];dw=a[:,2]-a[:,0];delta=q-a[:,0];det=dv[:,0]*dw[:,1]-dv[:,1]*dw[:,0];s=(delta[:,0]*dw[:,1]-delta[:,1]*dw[:,0])/det;t0=(dv[:,0]*delta[:,1]-dv[:,1]*delta[:,0])/det;hit=np.flatnonzero((s>.08)&(t0>.08)&(s+t0<.92))
  if len(hit):j=int(hit[0]);a0,a1,a2=tri[j];k=len(pts);pts.append(q.tolist());tri[j]=[a0,a1,k];tri.extend([[a1,a2,k],[a2,a0,k]])
 pts=np.array(pts);tri=np.array(tri);g=pts[len(b):];print('CDT refined',len(g),len(tri),flush=True)
# Constrained Delaunay edge flips; retain exact boundary and all vertices.
from collections import defaultdict, deque
tri=np.asarray(tri).copy()
def cross2(a,b,c):
 d=pts[b]-pts[a];e=pts[c]-pts[a];return d[0]*e[1]-d[1]*e[0]
def ccw(t):return tuple(t) if cross2(*t)>0 else tuple(t[::-1])
tri=[ccw(t) for t in tri]; E=defaultdict(set)
def edges(t):return [tuple(sorted((t[i],t[(i+1)%3]))) for i in range(3)]
for j,t in enumerate(tri):
 for e in edges(t):E[e].add(j)
outline=b.copy();queue=deque(E.keys());flips=0
while queue:
 e=queue.popleft(); js=E.get(e,set())
 if len(js)!=2:continue
 j,k=tuple(js);a,b=e;c=next(x for x in tri[j] if x not in e);d=next(x for x in tri[k] if x not in e)
 if c==d or E.get(tuple(sorted((c,d)))):continue
 if cross2(c,d,a)*cross2(c,d,b)>=-1e-18:continue
 u=pts[a]-pts[c];w0=pts[b]-pts[c];u2=pts[a]-pts[d];w2=pts[b]-pts[d]
 cot=(u@w0)/abs(cross2(c,a,b))+(u2@w2)/abs(cross2(d,a,b))
 if cot>=-1e-7:continue
 for l in (j,k):
  for ee in edges(tri[l]):E[ee].discard(l)
 tri[j]=ccw((c,d,a));tri[k]=ccw((d,c,b));flips+=1
 for l in (j,k):
  for ee in edges(tri[l]):E[ee].add(l);queue.append(ee)
 if flips>200000:raise RuntimeError('edge flips limit')
tri=np.array(tri);b=outline;print('flips',flips,flush=True)
# smooth interior with exact boundary fixed.
base=terms(g[:,0],g[:,1])@coef;err=v[b,1]-terms(xy[:,0],xy[:,1])@coef;dist,idx=cKDTree(xy).query(g,k=6);weights=1/np.maximum(dist,.01)**2;cor=(weights*err[idx]).sum(1)/weights.sum(1);dd=shapely.distance(shapely.points(g),p.boundary);fade=np.clip(1-dd/.35,0,1);fade=fade*fade*(3-2*fade);y=base+cor*fade
new=np.c_[g[:,0],y,g[:,1]];VV=np.vstack([v,new]).astype('float32').astype(float);mapping=np.r_[b,np.arange(len(v),len(VV))];a=pts[tri];cross=(a[:,1,0]-a[:,0,0])*(a[:,2,1]-a[:,0,1])-(a[:,1,1]-a[:,0,1])*(a[:,2,0]-a[:,0,0]);tri[cross<0]=tri[cross<0][:,::-1];newf=mapping[tri];keep=np.ones(len(f),bool);keep[ii]=False;FF=np.vstack([f[keep],newf]);used=np.unique(FF);mp=np.full(len(VV),-1);mp[used]=np.arange(len(used));U=VV[used];F=mp[FF];mm=trimesh.Trimesh(U,F,process=False)
print('mesh',mm.is_watertight,mm.is_winding_consistent,mm.euler_number,mm.area_faces.min(),len(mm.split(only_watertight=False)),flush=True)
assert mm.is_watertight and mm.is_winding_consistent and mm.area_faces.min()>1e-10 and len(mm.split(only_watertight=False))==1
assert np.array_equal(U[F[:keep.sum()]],v[f[keep]]) and np.array_equal(mm.bounds,m.bounds)
ll,hh=raster(U,F,xx[0],zz[0],.075,len(xx),len(zz));valid=np.isfinite(ll)&np.isfinite(lo);diff=ll[valid]-lo[valid];ref=terms(XX[mask],ZZ[mask])@coef;print('rms',np.sqrt(np.mean((lo[mask]-ref)**2)),np.sqrt(np.mean((ll[mask]-ref)**2)),'maxdiff',max(abs(diff)),flush=True)
# no new exterior silhouette changes and no inward movement into body/seat.
assert np.array_equal(np.isfinite(ll),np.isfinite(lo))
assert max(abs(diff))<.25
path=D/'R13_02D_Pechera.npz';np.savez_compressed(path,vertices=U.astype('float32'),faces=F.astype('int32'));np.savez_compressed(D/'R13_02D_Grupos.npz',Hexagono_superficie=np.unique(F[keep.sum():]),Hexagono_union_protegida=mp[b])
r=read('R13_02B_Report.json');r.update(revision='R13.02D',source='R13.02B; replacement of hexagon face only, existing contour and neighboring facets fixed',geometry_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),mesh=dict(vertices=len(U),triangles=len(F),watertight=bool(mm.is_watertight),winding_consistent=bool(mm.is_winding_consistent),components=1,volume_mm3=float(mm.volume),min_triangle_area_mm2=float(mm.area_faces.min()),euler_number=int(mm.euler_number)),local_retopology=dict(old_faces=len(ii),new_faces=len(newf),unchanged_faces=int(keep.sum()),boundary_vertices=len(b),new_interior_vertices=len(new),rms_before_mm=float(np.sqrt(np.mean((lo[mask]-ref)**2))),rms_after_mm=float(np.sqrt(np.mean((ll[mask]-ref)**2))),max_axial_change_mm=float(max(abs(diff))),bounds_unchanged=True,silhouette_samples_changed=0),manufacturing_release=False)
np.savez_compressed(D/'R13_02D_Seleccion.npz',old_face_ids=ii,kept_face_ids=np.flatnonzero(keep),coefficients=coef)
# actual recheck, not inherited metrics
bl=np.minimum(proj(body('Body_upper'))[0],proj(body('Body_lower'))[0]);aa,bb=proj((U,F));valid=np.isfinite(aa)&np.isfinite(bl);gap=bl[valid]-bb[valid];r['body_gap']=dict(samples=len(gap),median_mm=float(np.median(gap)),min_mm=float(min(gap)),negative=int(sum(gap<0)),method='axial projection')
for row in r['seats']:
 c=np.array(row['center']);n=np.array(row['normal']);q=grid(3);h0=rays((v,f),c,n,q);h=rays((U,F),c,n,q);cl=lambda x:x[np.r_[True,np.diff(x)>.00015]] if len(x) else x;h0=list(map(cl,h0));h=list(map(cl,h));row['multi_crossing_rays']=sum(len(x)!=2 for x in h);row['changed_axial_rays_vs_B']=sum(len(a)!=len(b) or (len(a)>0 and max(abs(a-b))>.0001) for a,b in zip(h,h0));row['floor_max_error_mm']=float(max(abs(x[0]-row['floor_mm']) for x in h if len(x)));row['minimum_actual_axial_floor_mm']=float(min(x[1]-x[0] for x in h if len(x)>=2));print(row['name'],row['changed_axial_rays_vs_B'],row['floor_max_error_mm'],flush=True)
r['limitations']=['Only central hexagon face retopologized. Existing chamfers, stepped plates and all other surfaces remain identical.','Inherited Euler -80 and extra magnetic crossings are not fixed; no global self-intersection audit.','No Blender or slicer execution; no fabrication release.'];(D/'R13_02D_Report.json').write_text(json.dumps(r,indent=2,default=lambda x:x.item()));print(r['local_retopology'],r['body_gap'],flush=True)
