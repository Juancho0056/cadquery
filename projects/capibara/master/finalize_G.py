from pathlib import Path
import numpy as np,trimesh,json,shapely
from shapely.geometry import Polygon
from scipy.spatial import cKDTree
m=trimesh.load('G_final2.stl',force='mesh');v=m.vertices.copy();f=m.faces.copy();par=np.arange(len(v))
def root(i):
 while par[i]!=i:par[i]=par[par[i]];i=par[i]
 return i
for a,b in cKDTree(v).query_pairs(.00002):par[root(b)]=root(a)
f=np.array([root(i) for i in range(len(v))])[f];f=f[(f[:,0]!=f[:,1])&(f[:,1]!=f[:,2])&(f[:,0]!=f[:,2])];m=trimesh.Trimesh(v,f,process=False);m.update_faces(m.unique_faces());m.remove_unreferenced_vertices()
assert m.is_watertight and m.is_winding_consistent and len(m.split(only_watertight=False))==1
W=m.vertices;F=m.faces
# clip along nearly vertical printing orientation. Use exact edge sharing; triangulate cap in 2D.
angle=-15.;a=np.deg2rad(angle);up=np.array([0,np.sin(a),np.cos(a)]);h=W@up;level=max(h.min()+1.65,32.398597445374776)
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
np.savez_compressed('R13_01G_Pechera.npz',vertices=mesh.vertices.astype('float32'),faces=mesh.faces.astype('int32'))
json.dump(dict(angle=angle,plane=level,normal=up.tolist(),cut_depth=float(level-h.min()),contact_area=float(sum(Polygon(flat[l]).area for l in loops)),before_cut_volume=float(m.volume),cut_volume=float(m.volume-mesh.volume),loops=len(loops)),open('R13_01G_Support.json','w'),indent=2)
