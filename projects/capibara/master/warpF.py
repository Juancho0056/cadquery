import numpy as np,trimesh,json,shapely
from scipy.spatial import cKDTree
from scipy.interpolate import LinearNDInterpolator,NearestNDInterpolator
from shapely.geometry import Polygon
A=np.load('R13_01E_Pechera.npz');E=np.load('R13_01E_Base.npz');V=A['vertices'].astype(float);F=A['faces'];n=len(E['vertices'])//2;out=E['vertices'][:n];inn=E['vertices'][n:];fit=np.load('fitF.npz'); coeff=fit['coeff'];terms=fit['terms']
def par(v):return np.c_[np.arctan2(v[:,0],-v[:,1]),v[:,2]]
def radius(v):return np.linalg.norm(v[:,:2],axis=1)
def interp(v,values,q):
 p=par(v); l=LinearNDInterpolator(p,values)(q);bad=~np.isfinite(l);l[bad]=NearestNDInterpolator(p,values)(q[bad]);return l
q=par(V);r=radius(V);x=q[:,0]/1.15;y=(q[:,1]-42)/17
def smooth_model(v,degree):
 q0=par(v);x0=q0[:,0]/1.15;y0=(q0[:,1]-42)/17;terms0=[(i,j) for i in range(0,degree+1,2) for j in range(degree+1-i)];M=np.array([x0**i*y0**j for i,j in terms0]).T;c=np.linalg.lstsq(M,radius(v),rcond=None)[0];return sum(t*x**i*y**j for t,(i,j) in zip(c,terms0))
ro=smooth_model(out,8);ri=smooth_model(inn,8);target=sum(c*x**i*y**j for c,(i,j) in zip(coeff,terms));delta=target-ro
# Smooth analytic displacement everywhere, avoiding interpolation creases on fused microtriangles.
w=np.clip((r-ri-.35)/np.maximum(ro-ri-.65,.6),0,1);w=w*w*(3-2*w)
# Lower strength on shoulder edges, keep previous geometry away from the lower surface.
w*=.65
# preserve exact magnet seats and adjacent body-facing geometry using axial coordinates
for s in json.load(open('R13_01E_Report.json'))['seats']:
 c=np.array(s['center']);ax=np.array(s['normal']);p=V-c;h=p@ax;d=np.linalg.norm(p-h[:,None]*ax,axis=1);m=np.clip((h-s['floor_mm'])/.85,0,1);m=m*m*(3-2*m);t=np.clip((d-3.5)/1.5,0,1);t=t*t*(3-2*t);w*=np.maximum(m,t)
W=V.copy();rr=r+w*delta;W[:,:2]*=(rr/r)[:,None];m=trimesh.Trimesh(W,F,process=False);print('warp',m.is_watertight,m.volume,np.max(abs(w*delta)),np.min(m.area_faces),flush=True)
# clip along nearly vertical printing orientation. Use exact edge sharing; triangulate cap in 2D.
angle=-15.;a=np.deg2rad(angle);up=np.array([0,np.sin(a),np.cos(a)]);h=W@up;level=h.min()+.75
verts=W.tolist();faces=[];cross={}; segments=[]
def cut(a,b):
 key=tuple(sorted((a,b)))
 if key not in cross:
  t=(level-h[a])/(h[b]-h[a]);cross[key]=len(verts);verts.append((W[a]+t*(W[b]-W[a])).tolist())
 return cross[key]
for f in F:
 ids=[];cuts=[]
 for a,b in zip(f,np.roll(f,-1)):
  if h[a]>=level:ids.append(int(a))
  if (h[a]>=level)!=(h[b]>=level):
   i=cut(a,b);ids.append(i);cuts.append(i)
 if len(cuts)==2:segments.append(cuts)
 for j in range(1,len(ids)-1):faces.append([ids[0],ids[j],ids[j+1]])
from collections import defaultdict
adj=defaultdict(list)
for a,b in segments:adj[a].append(b);adj[b].append(a)
assert all(len(t)==2 for t in adj.values())
loops=[];visited=set()
for first in adj:
 if first in visited:continue
 loop=[first];prev=None;cur=first
 while True:
  nxt=next(j for j in adj[cur] if j!=prev)
  if nxt==first:break
  loop.append(nxt);prev,cur=cur,nxt
 visited.update(loop);loops.append(loop)
print('loops',list(map(len,loops)),flush=True)
ex=np.array([1.,0,0]);ey=np.cross(up,ex);pts=np.array(verts);flat=np.c_[pts@ex,pts@ey];cap=[]
for loop in loops:
 poly=Polygon(flat[loop]);assert poly.is_valid
 # no nested loops expected for edge cut, verify externally
 lookup={tuple(flat[i]):i for i in loop}
 for t in shapely.get_parts(shapely.constrained_delaunay_triangles(poly)):
  xy=np.array(t.exterior.coords)[:3];ids=[lookup[tuple(p)] for p in xy];
  if np.linalg.det(np.array([xy[1]-xy[0],xy[2]-xy[0]]))>0:ids=ids[::-1]
  cap.append(ids)
 print('cap area',poly.area,flush=True)
mesh=trimesh.Trimesh(np.array(verts),np.array(faces+cap),process=False);mesh.remove_unreferenced_vertices();print('final',mesh.is_watertight,mesh.is_winding_consistent,mesh.volume,mesh.area_faces.min(),len(mesh.split(only_watertight=False)),flush=True)
assert mesh.is_watertight and mesh.is_winding_consistent and len(mesh.split(only_watertight=False))==1
np.savez_compressed('R13_01F_Pechera.npz',vertices=mesh.vertices.astype('float32'),faces=mesh.faces.astype('int32'))
json.dump(dict(angle=angle,plane=level,normal=up.tolist(),cut_depth=.75,contact_area=float(sum(Polygon(flat[l]).area for l in loops)),max_radial_change=float(np.max(abs(w*delta))),before_cut_volume=float(m.volume),cut_volume=float(m.volume-mesh.volume),loops=len(loops)),open('R13_01F_Parameters.json','w'),indent=2)
