"""Convert binary CGAL output to a single mesh, merging only microscopic duplicate edges."""
from pathlib import Path
import numpy as np, trimesh
from scipy.spatial import cKDTree
D=Path(__file__).resolve().parent
m=trimesh.load(D/'E_final2.stl',force='mesh');v=m.vertices.copy();f=m.faces.copy();par=np.arange(len(v))
def root(i):
 while par[i]!=i:par[i]=par[par[i]];i=par[i]
 return i
for a,b in cKDTree(v).query_pairs(.00002):par[root(b)]=root(a)
f=np.array([root(i) for i in range(len(v))])[f];f=f[(f[:,0]!=f[:,1])&(f[:,1]!=f[:,2])&(f[:,0]!=f[:,2])];m=trimesh.Trimesh(v,f,process=False);m.update_faces(m.unique_faces());m.remove_unreferenced_vertices()
assert m.is_watertight and m.is_winding_consistent and m.area_faces.min()>1e-12 and len(m.split(only_watertight=False))==1
np.savez_compressed(D/'R13_01E_Pechera.npz',vertices=m.vertices.astype('float32'),faces=m.faces.astype('int32'))
