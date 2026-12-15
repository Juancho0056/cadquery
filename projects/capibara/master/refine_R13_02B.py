from pathlib import Path
D=Path(__file__).resolve().parent
exec((D/'rebuild_R13_01.py').read_text().split('orig=armor')[0])
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix,diags
from scipy.sparse.csgraph import dijkstra
import hashlib
srcpath=D/'R13_02A_Pechera.npz';s=np.load(srcpath);v=s['vertices'].astype(float);f=s['faces'];m=trimesh.Trimesh(v,f,process=False)
# Actual top footprint traced on 0.075 mm projection; inset strictly inside original relief.
poly=Polygon([(-4.0,53.1),(3.1,53.1),(7.4,46.2),(3.2,39.1),(-4.2,39.1),(-8.3,46.2)])
xx=np.arange(-10,10,.075);zz=np.arange(37,55,.075);lo,hi=raster(v,f,xx[0],zz[0],.075,len(xx),len(zz));X,Z=np.meshgrid(xx,zz);pts=shapely.points(X,Z);dist=shapely.distance(pts,poly.boundary);inside=shapely.contains_xy(poly,X,Z)
# fit smooth symmetric curved top, robust IRLS; no flattening or change to profile.
def terms(x,z):
 x=(x+.5)/7;z=(z-46)/7
 return np.stack([np.ones_like(x),z,z*z,z**3,z**4,x*x,x*x*z,x*x*z*z,x**4],axis=-1)
mask=inside&(dist>1.1)&np.isfinite(lo);A=terms(X[mask],Z[mask]);b=lo[mask];w=np.ones(len(b))
for _ in range(8):
 coef=np.linalg.lstsq(A*w[:,None],b*w,rcond=None)[0];res=A@coef-b;w=np.minimum(1,.015/np.maximum(abs(res),1e-9))**.5
pr=terms(v[:,0],v[:,2])@coef;vd=shapely.distance(shapely.points(v[:,[0,2]]),poly.boundary);vi=shapely.contains_xy(poly,v[:,0],v[:,2]);near=abs(v[:,1]-pr)<.20
# Only outward-facing vertices on the top surface, no seat vertices. Smooth fade at edges.
edge=m.edges_unique;norm=m.vertex_normals;sel=vi&near&(norm[:,1]<-.3)&(vd>.45)
weight=np.clip((vd-.45)/.85,0,1);weight=weight*weight*(3-2*weight);dy=np.where(sel,np.clip(pr-v[:,1],-.12,.12)*weight,0.)
# Solve displacement against the actually visible triangles instead of individual vertex samples.
@njit
def visible(v,f,x0,z0,step,nx,nz):
 low=np.full((nz,nx),np.inf);idx=np.full((nz,nx),-1,np.int32);weights=np.zeros((nz,nx,3))
 for k in range(len(f)):
  a,b,c=v[f[k,0]],v[f[k,1]],v[f[k,2]];ex=b[0]-a[0];ez=b[2]-a[2];gx=c[0]-a[0];gz=c[2]-a[2];det=ex*gz-ez*gx
  if abs(det)<1e-12:continue
  i0=max(0,int(np.ceil((min(a[0],b[0],c[0])-x0)/step-1e-8)));i1=min(nx-1,int(np.floor((max(a[0],b[0],c[0])-x0)/step+1e-8)))
  j0=max(0,int(np.ceil((min(a[2],b[2],c[2])-z0)/step-1e-8)));j1=min(nz-1,int(np.floor((max(a[2],b[2],c[2])-z0)/step+1e-8)))
  for j in range(j0,j1+1):
   dz=z0+j*step-a[2]
   for i in range(i0,i1+1):
    dx=x0+i*step-a[0];s=(dx*gz-dz*gx)/det;w=(ex*dz-ez*dx)/det
    if s>=-1e-8 and w>=-1e-8 and s+w<=1+1e-8:
     y=a[1]+s*(b[1]-a[1])+w*(c[1]-a[1])
     if y<low[j,i]:
      low[j,i]=y;idx[j,i]=k;weights[j,i,0]=1-s-w;weights[j,i,1]=s;weights[j,i,2]=w
 return idx,weights
idx,weights=visible(v,f,xx[0],zz[0],.075,len(xx),len(zz));facids=idx[mask];vs=f[facids];ww=weights[mask];cand=np.unique(vs);cand=cand[sel[cand]];lookup=np.full(len(v),-1);lookup[cand]=np.arange(len(cand));jj=lookup[vs].ravel();rr=np.repeat(np.arange(len(vs)),3);ok=jj>=0;M=coo_matrix((ww.ravel()[ok],(rr[ok],jj[ok])),shape=(len(vs),len(cand))).tocsr()
from scipy.sparse.linalg import lsqr
sol=lsqr(M, A@coef-b,damp=1.5,atol=1e-9,btol=1e-9)[0];dy=np.zeros(len(v));dy[cand]=np.clip(sol,-.08,.08)
# Require lower residual on the real exterior after projection.
for scale in [1,.75,.5,.25,0]:
 W=v.copy();W[:,1]+=dy*scale;W=W.astype('float32').astype(float);n=trimesh.Trimesh(W,f,process=False);dot=np.einsum('ij,ij->i',m.face_normals,n.face_normals);affected=np.any(abs(W[f]-v[f])>0,axis=(1,2));ll,_=raster(W,f,xx[0],zz[0],.075,len(xx),len(zz));before=np.sqrt(np.mean((lo[mask]-A@coef)**2));after=np.sqrt(np.mean((ll[mask]-A@coef)**2))
 if np.all(dot[affected]>.2) and n.area_faces.min()>1e-9 and after<=before+1e-10:break
print('hex fit',len(b),'selected',len(cand),'moved',sum(abs(W[:,1]-v[:,1])>0),'scale',scale,'max',max(abs(W[:,1]-v[:,1])),'min dot',min(dot[affected]) if affected.any() else 1,'rms',before,after,flush=True)
# Interior fit: gentle broad displacement with magnet and rim protection; keep exterior immutable.
B=body('Body_upper');L=body('Body_lower');bl=np.minimum(proj(B)[0],proj(L)[0]); oldlo,oldhi=proj((v,f));newlo,newhi=proj((W,f));
# Avoid altering complex topology: only interior oriented toward body; graph-distance taper around protected faces.
fc=m.triangles_center;rad=fc.copy();rad[:,2]=0;rad/=np.linalg.norm(rad,axis=1)[:,None];dn=(rad*m.face_normals).sum(1);protect=np.zeros(len(v),bool);protect[np.unique(f[dn>-.45])]=True
report=read('R13_02A_Report.json')
for seat in report['seats']:
 q=(v-np.array(seat['center']))@frame(seat['normal']);protect|=(np.linalg.norm(q[:,:2],axis=1)<7)&(q[:,2]<6.5)
length=np.linalg.norm(v[edge[:,0]]-v[edge[:,1]],axis=1);G=coo_matrix((np.r_[length,length],(np.r_[edge[:,0],edge[:,1]],np.r_[edge[:,1],edge[:,0]])),shape=(len(v),len(v))).tocsr();dist=dijkstra(G,indices=np.flatnonzero(protect),min_only=True);w=np.clip(dist/2.5,0,1);w=w*w*(3-2*w)
bf=fill(bl);smooth=ndi.gaussian_filter(ndi.minimum_filter(bf,size=5),3);target=np.minimum(smooth,bf)-.65; tg=RegularGridInterpolator((zs,xs),target,bounds_error=False,fill_value=-100)(v[:,[2,0]])
def S(x):x=np.clip(x,0,1);return x*x*(3-2*x)
window=S((24-abs(v[:,0]+.5))/9)*S((52-v[:,2])/8)*S((v[:,2]-26)/6)
move=np.minimum(np.maximum(tg-v[:,1],0),.65)*window*w
Adj=coo_matrix((np.ones(2*len(edge)),(np.r_[edge[:,0],edge[:,1]],np.r_[edge[:,1],edge[:,0]])),shape=(len(v),len(v))).tocsr();P=diags(1/np.maximum(1,np.asarray(Adj.sum(axis=1)).ravel()))@Adj
for i in range(12):move=.5*move+.5*(P@move);move[protect]=0
valid=np.isfinite(oldlo)&np.isfinite(bl);gap0=bl[valid]-oldhi[valid]
for factor in [1,.5,.25,0]:
 U=W.copy();U[:,1]+=factor*move;U=U.astype('float32').astype(float);mm=trimesh.Trimesh(U,f,process=False);dot2=np.einsum('ij,ij->i',m.face_normals,mm.face_normals);aa,bb=proj((U,f));gap=bl[valid]-bb[valid];outside=np.isfinite(aa)&np.isfinite(newlo); ext=np.max(abs(aa[outside]-newlo[outside]));
 if min(dot2)>.2 and mm.area_faces.min()>1e-9 and min(gap)>.25 and ext<.0001:break
print('interior',factor,'move',max(factor*move),'median before after',np.median(gap0),np.median(gap),'exterior delta',ext,flush=True)
# Strict cavity ray comparison; revert interior if a single seat changes.
for row in report['seats']:
 c=np.array(row['center']);n=np.array(row['normal']);q=grid(3);h0=rays((v,f),c,n,q);h=rays((U,f),c,n,q);cl=lambda x:x[np.r_[True,np.diff(x)>.00015]] if len(x) else x
 h0=list(map(cl,h0));h=list(map(cl,h));changes=sum(len(a)!=len(b) or (len(a)>0 and max(abs(a-b))>.0001) for a,b in zip(h,h0));print(row['name'],'changed ray',changes,flush=True);row['changed_axial_rays_vs_A']=changes;row['multi_crossing_rays']=sum(len(x)!=2 for x in h);row['minimum_actual_axial_floor_mm']=float(min(x[1]-x[0] for x in h if len(x)>=2));row['floor_max_error_mm']=float(max(abs(x[0]-row['floor_mm']) for x in h if len(x)));row['pass_sampled']=False
# Final bounded modification.
assert mm.is_watertight and mm.is_winding_consistent and len(mm.split(only_watertight=False))==1
assert np.allclose(mm.bounds,m.bounds,atol=1e-6)
path=D/'R13_02B_Pechera.npz';np.savez_compressed(path,vertices=U.astype('float32'),faces=f.astype('int32'))
changed=np.flatnonzero(np.any(U!=v,axis=1));hexids=np.flatnonzero(np.any(W!=v,axis=1));intids=np.flatnonzero(np.any(U!=W,axis=1));np.savez_compressed(D/'R13_02B_Grupos.npz',Hexagono_refinado=hexids,Interior_refinado=intids)
# Compare surface slope/residual in the inner region of the hex; no guarantee of global repair.
lo2,_=raster(U,f,xx[0],zz[0],.075,len(xx),len(zz));ref=terms(X[mask],Z[mask])@coef
r0=lo[mask]-ref;r1=lo2[mask]-ref
report.update(revision='R13.02B',source='R13.02A; local top hexagon fit and protected inner adjustment; no scaling or silhouette cuts',geometry_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),mesh=dict(vertices=len(U),triangles=len(f),watertight=bool(mm.is_watertight),winding_consistent=bool(mm.is_winding_consistent),components=1,volume_mm3=float(mm.volume),min_triangle_area_mm2=float(mm.area_faces.min()),euler_number=int(mm.euler_number)),refinement=dict(changed_vertices=len(changed),hex_vertices=len(hexids),inner_vertices=len(intids),hex_max_displacement_mm=float(np.max(abs(W-v))),inner_max_displacement_mm=float(np.max(abs(U-W))),hex_rms_to_fit_before_mm=float(np.sqrt(np.mean(r0*r0))),hex_rms_to_fit_after_mm=float(np.sqrt(np.mean(r1*r1))),min_face_normal_dot=float(min(dot2)),bounds_preserved=True,faces_unchanged=True),body_gap=dict(samples=len(gap),median_mm=float(np.median(gap)),min_mm=float(min(gap)),negative=int(sum(gap<0)),method='axial projection'),manufacturing_release=False)
# Re-evaluate neighboring parts and orientation for new final mesh, not inherited values.
results={}
for ident,file in [('P01_01','R12C19J4_Casco.npz'),('P01_02','R12C19J3_Mascara.npz'),('P05_01','R12C20D_Correa.npz'),('P06_05','R12C20EF_P06_05.npz'),('P06_06','R12C20EF_P06_06.npz')]:
 c,e=proj(armor(ident,file));it=np.minimum(bb,e)-np.maximum(aa,c);results[ident]=dict(overlap_samples=int(np.sum(it>0)),max_projected_overlap_mm=float(max(0,np.max(it))))
report['neighbors']=results;report['exterior']=dict(bounds_mm=mm.bounds.tolist(),silhouette_samples_changed=int(np.sum(np.isfinite(aa)!=np.isfinite(oldlo))),max_axial_difference_vs_A_mm=float(np.max(abs(aa[np.isfinite(aa)&np.isfinite(oldlo)]-oldlo[np.isfinite(aa)&np.isfinite(oldlo)]))))
ori=[]
for angle in range(-90,181,15):
 r=np.deg2rad(angle);up=np.array([0,np.sin(r),np.cos(r)]);dots=mm.face_normals@up;z=U@up;contact=z[f].max(1)<=z.min()+.2;ori.append(dict(tilt_x_deg=angle,downward_area_mm2=float(mm.area_faces[dots<-np.sqrt(.5)].sum()),near_bed_area_mm2=float(mm.area_faces[contact].sum()),height_mm=float(np.ptp(z))))
report['orientation_screen']=ori
report['limitations']=['Inherited topology (Euler -80), extra seat crossings and global self-intersections not certified.','No new perimeter bevel or integral print support; original contour retained.','No Blender or slicer execution. Local refinement only, not fabrication release.','Hexagon fit uses a protected inset and does not reconstruct its boundary.']
report['design_decisions']=['Original 02A geometry and topology retained; modify only interior of hex face and safe inner vertices.','No change to dimensions of magnets or seating geometry; verify sampled ray changes.','No cut or global bevel on perimeter to preserve original plates.']
(D/'R13_02B_Report.json').write_text(json.dumps(report,indent=2,allow_nan=False,default=lambda x:x.item()));print(json.dumps(report['refinement'],indent=2),report['body_gap'],report['exterior'],results,flush=True)
