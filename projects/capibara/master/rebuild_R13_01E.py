from pathlib import Path
import numpy as np, json, trimesh, shapely
from shapely.geometry import Polygon, LineString
from shapely.ops import polygonize
from scipy.spatial import cKDTree
import matplotlib.tri as mt
D=Path(__file__).resolve().parent
A=np.load(D/'R13_01D_Carcasa.npz'); V=A['vertices'].astype(float);F=A['faces'];P=A['parameter'];N=len(P);sf=F[np.all(F<N,axis=1)];inner=V[N:];norm=A['normal'];base=inner+A['base_thickness'][:,None]*norm
# Regularize the lower visible exterior independently of the abdomen clearance.
# Fit a smooth radial surface to the unaffected sides, and move only outward.
from scipy.ndimage import gaussian_filter
u,z=P.T; r0=np.linalg.norm(base[:,:2],axis=1); phi=np.arctan2(base[:,0],-base[:,1]);
def ss(x):
 x=np.clip(x,0,1);return x*x*(3-2*x)
q=(np.abs(u)<=18)&(z>=27)&(z<=36)&((np.abs(u)>=7)|(z>=32.5))
def design(u,z):
 x=u/15;y=(z-32)/5;return np.c_[np.ones(len(x)),x*x,x**4,y,y*y,y**3,x*x*y,x*x*y*y]
coeff=np.linalg.lstsq(design(u[q],z[q]),r0[q],rcond=None)[0];target=design(u,z)@coeff
# One broad, smooth outward allowance instead of the tiny local bump.
central=(np.abs(u)<=12)&(z>=29)&(z<=34.5);allow=max(0,float(np.max(r0[central]-target[central])))+.12
outline0=Polygon(json.loads((D/'R13_01D_Parameters.json').read_text())['outline']);dist=shapely.distance(shapely.points(P),outline0.boundary)
w=ss((17-np.abs(u))/4)*ss((z-25)/3)*ss((37-z)/2)*ss(dist/2)
# Avoid a discontinuous max operation: target is above the original across the main panel.
rnew=r0+w*np.maximum(target+allow-r0,0)
base=base.copy();base[:,0]=rnew*np.sin(phi);base[:,1]=-rnew*np.cos(phi)
print('lower exterior allowance',allow,'max radial addition',np.max(rnew-r0),flush=True)
baseV=np.vstack([base,inner]); shell=trimesh.Trimesh(baseV,F,process=False)
assert shell.is_watertight and shell.is_winding_consistent
shell.export(D/'E_shell.stl');np.savez_compressed(D/'R13_01E_Base.npz',vertices=baseV.astype('float32'),faces=F.astype('int32'))
tri=mt.Triangulation(P[:,0],P[:,1],sf);near=cKDTree(P)
def interpolation(vals,q):
 a=np.stack([np.asarray(mt.LinearTriInterpolator(tri,vals[:,i])(q[:,0],q[:,1]).filled(np.nan)) for i in range(vals.shape[1])],1); bad=~np.isfinite(a).all(1)
 if bad.any():a[bad]=vals[near.query(q[bad])[1]]
 return a
outline=Polygon(json.loads((D/'R13_01D_Parameters.json').read_text())['outline'])
hexagon=[(-4.3,40.1),(-7.65,47.0),(-4.2,51.8),(4.2,51.8),(7.65,47.0),(4.3,40.1)]
left=[(-14.7,40.0),(-29.8,48.0),(-32.2,51.0),(-32.2,54.0),(-29.6,56.7),(-21.0,56.0),(-13.9,53.9),(-10.9,53.9),(-8.9,46.1)]
lower=[(-11.6,29.8),(-14.5,32.0),(-12.3,34.1),(12.3,34.1),(14.5,32.0),(11.6,29.8)]
band=[(-29.5,45.0),(-23.1,41.6),(-15.3,37.2),(-10.8,36.6),(10.8,36.6),(15.3,37.2),(23.1,41.6),(29.5,45.0),(27.8,42.1),(21.1,38.0),(13.9,35.1),(-13.9,35.1),(-21.1,38.0),(-27.8,42.1)]
spec=[('Hexagono',hexagon,1.25,.55),('Panel_L',left,1.10,.55),('Panel_R',[(-x,z) for x,z in left],1.10,.55),('Placa_inferior',lower,.85,.50),('Banda',band,.65,.43)]
polys=[]; data={}; details=[]
for name,coords,h,bevel in spec:
 q=Polygon(coords).buffer(0).intersection(outline.buffer(-.85));q=shapely.set_precision(q,1e-4);r=shapely.set_precision(q.buffer(-bevel,join_style=2,mitre_limit=2),1e-4)
 assert q.geom_type=='Polygon' and r.geom_type=='Polygon' and not r.is_empty,(name,q.geom_type,r.geom_type)
 for prior in polys: assert prior.distance(q)>.18,(name,prior.distance(q))
 polys.append(q)
 lines=[q.boundary,r.boundary];x0,z0,x1,z1=q.bounds
 for x in np.arange(np.floor(x0/.65)*.65,x1,.65):lines.append(LineString([(x,z0-1),(x,z1+1)]))
 for z in np.arange(np.floor(z0/.65)*.65,z1,.65):lines.append(LineString([(x0-1,z),(x1+1,z)]))
 pts=[];f=[];lookup={}
 def vid(a):
  k=tuple(np.round(a,4))
  if k not in lookup:lookup[k]=len(pts);pts.append(k)
  return lookup[k]
 for cell in polygonize(shapely.union_all(lines,grid_size=1e-4)):
  if not q.covers(cell.representative_point()):continue
  for t in shapely.get_parts(shapely.constrained_delaunay_triangles(cell)):
   a=np.asarray(t.exterior.coords)[:3];ids=[vid(p) for p in a];cross=np.linalg.det([a[1]-a[0],a[2]-a[0]])
   if len(set(ids))!=3 or abs(cross)<1e-12:continue
   f.append(ids if cross>0 else ids[::-1])
 pts=np.array(pts);f=np.array(f);nn=len(pts);ed=np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]);_,ii,ct=np.unique(np.sort(ed,axis=1),axis=0,return_index=True,return_counts=True);bd=ed[ii[ct==1]]
 p=interpolation(base,pts);n=interpolation(norm,pts);n/=np.linalg.norm(n,axis=1)[:,None]
 if name=='Placa_inferior':
  phi=np.arctan2(p[:,0],-p[:,1]);n=np.c_[np.sin(phi),-np.cos(phi),np.zeros(len(phi))]
 sp=shapely.points(pts);do=shapely.distance(sp,q.boundary);di=shapely.distance(sp,r.boundary);alpha=do/np.maximum(do+di,1e-10);alpha[shapely.covers(r,sp)]=1;alpha[np.unique(bd)]=0
 top=p+(.18+(h-.18)*alpha)[:,None]*n;bot=p-.45*n
 vv=np.vstack([top,bot]);ff=np.vstack([f,f[:,::-1]+nn,[[b,a,a+nn] for a,b in bd],[[b,a+nn,b+nn] for a,b in bd]])
 m=trimesh.Trimesh(vv,ff,process=False);assert m.is_watertight and m.is_winding_consistent and m.volume>0,(name,m.is_watertight,m.volume)
 m.export(D/f'E_{name}.stl');data[name+'_v']=vv.astype('float32');data[name+'_f']=ff.astype('int32');details.append(dict(name=name,contour=list(q.exterior.coords),inset=list(r.exterior.coords),height_mm=h,bevel_parameter_mm=bevel,volume_mm3=m.volume,triangles=len(ff)))
 print(name,len(ff),m.volume,flush=True)
np.savez_compressed(D/'R13_01E_Relieves.npz',**data)
(D/'R13_01E_Parameters.json').write_text(json.dumps(dict(panels=details,minimum_panel_separation_parameter_mm=min(a.distance(b) for i,a in enumerate(polys) for b in polys[i+1:]),note='u=30 atan2(x,-y), z; widths are parametric, not exact 3D distances; D base and inner unchanged'),indent=2))
(D/'E.scad').write_text('difference(){union(){'+''.join('import("'+n+'");' for n in ['E_shell.stl','D_boss0.stl','D_boss1.stl']+[f'E_{name}.stl' for name,_,_,_ in spec])+'}import("D_cut0.stl");import("D_cut1.stl");}')
