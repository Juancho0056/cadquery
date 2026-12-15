from pathlib import Path
D=Path(__file__).resolve().parent
exec((D/'rebuild_R13_01.py').read_text().split('orig=armor')[0])
from scipy.optimize import linprog
A=np.load(D/'R13_01A_Pechera.npz'); v=A['vertices'].astype(float); f=A['faces']; N=len(v)//2
# Subdivide both sheets consistently; retain exactly the original piecewise planar interior.
F0=f[np.all(f<N,axis=1)]; e=np.vstack([F0[:,[0,1]],F0[:,[1,2]],F0[:,[2,0]]]); ue,inv=np.unique(np.sort(e,axis=1),axis=0,return_inverse=True); ab,bc,ca=(inv.reshape(3,-1)+N); a,b,c=F0.T
Fnew=np.vstack([np.c_[a,ab,ca],np.c_[ab,b,bc],np.c_[ca,bc,c],np.c_[ab,bc,ca]])
vo=np.vstack([v[:N],v[:N][ue].mean(1)]); vi=np.vstack([v[N:],v[N:][ue].mean(1)]); v=np.vstack([vo,vi]); N=len(vo)
ed=np.vstack([Fnew[:,[0,1]],Fnew[:,[1,2]],Fnew[:,[2,0]]]);_,ix,ct=np.unique(np.sort(ed,axis=1),axis=0,return_index=True,return_counts=True);border=ed[ix[ct==1]]
side=np.array([[b,a,a+N] for a,b in border]+[[b,a+N,b+N] for a,b in border]); f=np.vstack([Fnew,Fnew[:,::-1]+N,side]);p=v[:N][:,[0,2]]; I=v[N:,1]; old=v[:N,1]
# Analytic exterior: symmetric low-order polynomial plus defined chamfers.
hexagon=[(-4.5,54),(4.5,54),(8,47.2),(4.5,39.6),(-4.5,39.6),(-8,47.2)]
left=[(-30.4,50),(-23.6,59.0),(-12,55.5),(-9.6,54.9),(-8.8,48.0),(-8.5,46),(-16,39.5),(-28,47)]
right=[(-x,z) for x,z in left]
lower=[(-14,35.1),(14,35.1),(17,32),(13,29.5),(-13,29.5),(-17,32)]
mid=[(-29,45.5),(-17,37.2),(-12,36.3),(12,36.3),(17,37.2),(29,45.5),(28,40.7),(15,33.7),(-15,33.7),(-28,40.7)]
polys=[(Polygon(hexagon),1.45,.65),(Polygon(left),1.2,.65),(Polygon(right),1.2,.65),(Polygon(lower),.9,.65),(Polygon(mid),.65,.65)]
def relief(p):
 x,z=p.T; pts=shapely.points(x,z); result=[]
 for poly,h,b in polys:
  d=shapely.distance(pts,poly.boundary); result.append(h*np.clip(np.where(shapely.contains_xy(poly,x,z),d,0)/b,0,1))
 return np.maximum.reduce(result)
from scipy.interpolate import BSpline
# Symmetric tensor-product cubic surface; knot distances deliberately broad.
knx=np.array([0]*4+[.25,.60]+[1.1]*4,dtype=float); knz=np.array([0]*4+[.3,.62]+[1.1]*4,dtype=float)
shape=(len(knx)-4,len(knz)-4); powers=[(i,j) for i in range(shape[0]) for j in range(shape[1])]
def basis(p):
 x=(p[:,0]/32)**2;z=(p[:,1]-23)/38
 bx=BSpline.design_matrix(np.clip(x,0,1.1),knx,3).toarray();bz=BSpline.design_matrix(np.clip(z,0,1.1),knz,3).toarray()
 return (bx[:,:,None]*bz[:,None,:]).reshape(len(p),-1)
M=basis(p); R=relief(p); target=old+R
c0=np.linalg.lstsq(np.vstack([M,np.eye(M.shape[1])*.25]),np.r_[target,np.full(M.shape[1],-28)*.25],rcond=None)[0]
a,b=proj((v,f));gz,gx=np.gradient(fill(b),step); fac=np.sqrt(1+gx*gx+gz*gz)
F=RegularGridInterpolator((zs,xs),fac)(p[:,::-1]); upper=I-1.80*F+R
seats=read('R13_01A_Report.json')['seats']; rows=[M,-M[::2]]; bounds=[upper,-(old+R-4.1)[::2]]
for s in seats:
 c=np.array(s['center']);n=np.array(s['normal']);q=grid(4.7);rad=np.linalg.norm(q,axis=1);fr=frame(n); t=np.where(rad<=3.4,s['floor_mm']+1.45,s['base_mm']+.5); P=c+np.c_[q,t]@fr.T
 pp=P[:,[0,2]];rows.append(basis(pp));bounds.append(P[:,1]+relief(pp))
C=np.vstack(rows); d=np.concatenate(bounds); k=len(c0)
T=M[::24]; goal=target[::24]; m=len(goal)
from scipy.sparse import csr_matrix, hstack, vstack, eye
Aub=vstack([hstack([csr_matrix(C),csr_matrix((len(C),m+k))]),hstack([csr_matrix(T),-eye(m),csr_matrix((m,k))]),hstack([-csr_matrix(T),-eye(m),csr_matrix((m,k))]),hstack([eye(k),csr_matrix((k,m)),-eye(k)]),hstack([-eye(k),csr_matrix((k,m)),-eye(k)])]).tocsr()
bub=np.r_[d,goal,-goal,c0,-c0]
obj=np.r_[-.65*T.sum(axis=0),np.ones(m),np.array([8 for i,j in powers])]
res=linprog(obj,A_ub=Aub,b_ub=bub,bounds=[(None,None)]*k+[(0,None)]*(m+k),method='highs');assert res.success,res.message
coef=res.x[:k]; new=M@coef-R; w=v.copy();w[:N,1]=new
mesh=trimesh.Trimesh(w,f,process=False)
print('coef',coef,'change',np.percentile(new-old,[0,5,50,95,100]),'volume',mesh.volume,'topology',mesh.is_watertight,flush=True)
np.savez_compressed(D/'R13_01B_Pechera.npz',vertices=w.astype('float32'),faces=f.astype('int32'))
(D/'R13_01B_Exterior.json').write_text(json.dumps(dict(type="tensor_cubic_bspline",knots_x_squared=knx.tolist(),knots_z=knz.tolist(),control_shape=shape,coefficients=coef.tolist(),x_scale_mm=32,z_center_mm=23,z_scale_mm=38,panels=[dict(contour=list(poly.exterior.coords)[:-1],height_mm=h,bevel_projected_mm=b) for poly,h,b in polys]),indent=2))
