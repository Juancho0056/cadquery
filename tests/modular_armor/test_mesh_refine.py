import numpy as np
from modular_armor.mesh_refine import subdivide,guarded_projection,triangulate

def test_quad():
    v=np.array([[0.,0,0],[1,0,0],[1,1,0],[0,1,0]]);f=np.array([[0,1,2,3]])
    w,g=subdivide(v,f);assert w.shape==(9,3) and g.shape==(4,4)
    assert np.array_equal(w[:4],v)
    x,r=guarded_projection(w,g,w+[0,0,1]);assert np.allclose(x,w+[0,0,1]) and r['backed_off_vertices']==0

def test_flip_guard():
    v=np.array([[0.,0,0],[1,0,0],[1,1,0],[0,1,0]]);f=np.array([[0,1,2,3]])
    q=v.copy();q[1]=[-1,0,0]
    x,r=guarded_projection(v,f,q);assert r['backed_off_vertices']>0
    t=triangulate(f);n=np.cross(x[t[:,1]]-x[t[:,0]],x[t[:,2]]-x[t[:,0]])
    assert np.all(n[:,2]>=.15)
