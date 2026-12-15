from pathlib import Path
import numpy as np,json
from scipy import ndimage as ndi
from scipy.interpolate import RegularGridInterpolator
from numba import njit
import shapely
from shapely.geometry import Polygon,box
from skimage.measure import find_contours
import trimesh
D=Path(__file__).resolve().parent
exec((D/'audit_magnets.py').read_text().split('B=body')[0])
@njit
def raster(v,f,x0,z0,step,nx,nz):
    low=np.full((nz,nx),np.inf);high=np.full((nz,nx),-np.inf)
    for tri in f:
        a,b,c=v[tri[0]],v[tri[1]],v[tri[2]]
        ex=b[0]-a[0];ez=b[2]-a[2];gx=c[0]-a[0];gz=c[2]-a[2];det=ex*gz-ez*gx
        if abs(det)<1e-12:continue
        i0=max(0,int(np.ceil((min(a[0],b[0],c[0])-x0)/step-1e-8)));i1=min(nx-1,int(np.floor((max(a[0],b[0],c[0])-x0)/step+1e-8)))
        j0=max(0,int(np.ceil((min(a[2],b[2],c[2])-z0)/step-1e-8)));j1=min(nz-1,int(np.floor((max(a[2],b[2],c[2])-z0)/step+1e-8)))
        for j in range(j0,j1+1):
            dz=z0+j*step-a[2]
            for i in range(i0,i1+1):
                dx=x0+i*step-a[0];s=(dx*gz-dz*gx)/det;w=(ex*dz-ez*dx)/det
                if s>=-1e-8 and w>=-1e-8 and s+w<=1+1e-8:
                    y=a[1]+s*(b[1]-a[1])+w*(c[1]-a[1]);low[j,i]=min(low[j,i],y);high[j,i]=max(high[j,i],y)
    return low,high
step=.2;x0=-35.;z0=20.;nx=351;nz=226
xs=x0+np.arange(nx)*step;zs=z0+np.arange(nz)*step;X,Z=np.meshgrid(xs,zs)
def proj(mesh):return raster(*mesh,x0,z0,step,nx,nz)
def fill(a):
    bad=~np.isfinite(a);return a[tuple(ndi.distance_transform_edt(bad,return_distances=False,return_indices=True))]
orig=armor('P03_01','armadura_original/P03_01.npz'); prev=armor('P03_01','R12C20A_Pechera.npz');B=body('Body_upper');L=body('Body_lower')
lo,hi=proj(orig);pl,ph=proj(prev);bl,bh=proj(B);ll,lh=proj(L);bl=np.minimum(bl,ll)
mask=np.isfinite(lo);mask=ndi.binary_fill_holes(ndi.binary_closing(mask,iterations=1));cont=max(find_contours(mask.astype(float),.5),key=len);poly=Polygon(np.c_[x0+cont[:,1]*step,z0+cont[:,0]*step]).simplify(.22,preserve_topology=True);poly=poly.buffer(0)
# Smooth the real body envelope, keep conservatively outside its sampled surface.
bodyf=fill(bl); smooth=ndi.gaussian_filter(ndi.minimum_filter(bodyf,size=5),3.5); inside=np.minimum(smooth,bodyf)-.48
old_outer=fill(lo);old_inner=fill(hi)
# Rebuild the visual language as clean, bevelled polygon panels, independent of old triangulation.
# Coordinates traced from the original orthographic projection (mm).
def panel(coords, height, bevel=.75):
 p=Polygon(coords); points=shapely.points(X,Z); dist=shapely.distance(points,p.boundary); signed=np.where(shapely.contains_xy(p,X,Z),dist,-dist)
 u=np.clip(signed/bevel,0,1);return height*u*u*(3-2*u)
hexagon=[(-4.8,54),(4.1,54),(7.7,47.2),(4.0,39.6),(-5.1,39.6),(-8.6,47.2)]
left=[(-31,50),(-24,60.3),(-12,55.5),(-9.4,54.9),(-8.1,48.0),(-7.7,45.8),(-16,39.0),(-28,47)]
right=[(-x-1,z) for x,z in left]
lower=[(-15,35.2),(14,35.2),(17.0,32),(13.4,29.5),(-14.4,29.5),(-18,32)]
# A broad upper-panel foundation accommodates the existing magnets without two visible bosses.
# Use a single smooth thickened band, softly merging into the lower shell.
xx=np.abs(X+.5); tx=np.clip((25-xx)/12,0,1);tz=np.clip((Z-32)/8,0,1)*np.clip((58-Z)/9,0,1)
foundation=2.0+2.2*(tx*tx*(3-2*tx))*(tz*tz*(3-2*tz))
# Add a subtle intermediate layer below the upper plates.
mid=[(-30,46),(-17,37.5),(-12,36),(11,36),(16,37.5),(29,46),(28,41),(15,33),(-16,33),(-29,41)]
relief=np.maximum.reduce([panel(left,1.0),panel(right,1.0),panel(hexagon,1.35),panel(lower,.8),panel(mid,.5)])
# Increase axial gauge on inclined side walls to avoid a thin physical shell.
gz,gx=np.gradient(inside,step); normal_factor=np.sqrt(1+gx*gx+gz*gz)
need=np.minimum(6.5,1.75*normal_factor)
need=ndi.gaussian_filter(ndi.maximum_filter(need,size=5),2)
foundation=np.maximum(foundation,need)
# Improve weak local gauge; maintain a smooth depth field.
required=1.85*normal_factor
foundation=np.maximum(foundation,ndi.gaussian_filter(ndi.maximum_filter(required,size=5),1.2))
outer=inside-foundation-relief
# Trim both upper shoulders symmetrically for clearance to the chin guard.
capx=np.linspace(-35,35,281); u=np.clip((np.abs(np.abs(capx)-20.7)-2.0)/3.0,0,1)
capz=58.0+4.5*u*u*(3-2*u)
cap=Polygon([(-35,19),(35,19)]+list(zip(capx[::-1],capz[::-1])))
poly=poly.intersection(cap).simplify(.08,preserve_topology=True)
mask=shapely.contains_xy(poly,X,Z)
seats=read('R12C21B_Report.json')['chest_proposed_seats']
# enforce simple thickness, small edge bevel via inner/outer contours unchanged in plan.
# Save data for visual inspection.
np.savez(D/'R13_01A_fields.npz',x=xs,z=zs,old=lo,oldinner=hi,body=bl,inner=inside,outer=outer,mask=mask,relief=relief)
# Structured grid clipped to a simplified, source-derived boundary; independent topology.
pts=[]; faces=[];lookup={}
def vid(x,z):
 k=(round(float(x),7),round(float(z),7))
 if k not in lookup:lookup[k]=len(pts);pts.append(k)
 return lookup[k]
minx,minz,maxx,maxz=poly.bounds; spacing=.55
for x in np.arange(np.floor(minx/spacing)*spacing,maxx,spacing):
 for z in np.arange(np.floor(minz/spacing)*spacing,maxz,spacing):
  p=poly.intersection(box(x,z,x+spacing,z+spacing))
  if p.is_empty or p.area<1e-10:continue
  for t in shapely.get_parts(shapely.constrained_delaunay_triangles(p)):
   if t.geom_type!='Polygon' or t.area<1e-10:continue
   xy=np.asarray(t.exterior.coords)[:3];a,b,c=xy;cross=np.cross(b-a,c-a);idx=[vid(*q) for q in xy];faces.append(idx if cross>0 else idx[::-1])
pts=np.array(pts);f=np.array(faces);q=pts[:,::-1];I=RegularGridInterpolator((zs,xs),inside)(q);O=RegularGridInterpolator((zs,xs),outer)(q);N=len(pts)
v=np.vstack([np.c_[pts[:,0],O,pts[:,1]],np.c_[pts[:,0],I,pts[:,1]]]);
# x,z CCW points face toward -Y. Side walls follow boundary directed edges.
ed=np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]);_,ix,ct=np.unique(np.sort(ed,axis=1),axis=0,return_index=True,return_counts=True);border=ed[ix[ct==1]]
side=np.array([[b,a,a+N] for a,b in border]+[[b,a+N,b+N] for a,b in border]);F=np.vstack([f,f[:,::-1]+N,side]);m=trimesh.Trimesh(v,F,process=False)
print('shell',len(v),len(F),m.is_watertight,m.is_winding_consistent,m.volume, len(m.split(only_watertight=False)), 'minarea',m.area_faces.min(),flush=True)
np.savez_compressed(D/'R13_01A_Pechera.npz',vertices=v.astype('float32'),faces=F.astype('int32'))
# diagnostics from actual reprojected shell
nl,nh=proj((v,F));valid=np.isfinite(nl)&np.isfinite(bl);gap=bl[valid]-nh[valid];print('gap',np.min(gap),np.median(gap),np.sum(gap<0),len(gap),'outer old diff',np.nanmedian((lo-nl)[valid&np.isfinite(lo)]),flush=True)
print('bounds',m.bounds,'relief',np.percentile(relief[mask],[0,25,50,75,100]),flush=True)
