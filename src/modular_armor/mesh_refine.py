"""Generic quad refinement in local coordinates. Projection target supplied by caller."""
import numpy as np

def triangulate(f):
    return np.concatenate((f[:,[0,1,2]],f[:,[0,2,3]]))

def subdivide(v,f):
    edges=np.sort(np.stack((f,np.roll(f,-1,axis=1)),axis=-1).reshape(-1,2),axis=1)
    e,ix=np.unique(edges,axis=0,return_inverse=True)
    m=ix.reshape(-1,4)+len(v);c=np.arange(len(f))+len(v)+len(e)
    w=np.vstack((v,v[e].mean(1),v[f].mean(1)))
    g=np.concatenate([np.c_[f[:,j],m[:,j],c,m[:,(j-1)%4]] for j in range(4)])
    return w,g

def guarded_projection(w,g,q):
    """Back off moves when triangle normals change excessively. Not an intersection test."""
    t=triangulate(g);n0=np.cross(w[t[:,1]]-w[t[:,0]],w[t[:,2]]-w[t[:,0]])
    sq=(n0*n0).sum(1)
    if not np.isfinite(q).all() or np.any(sq<=0):raise ValueError('Invalid projection or degenerate input')
    a=np.ones(len(w));delta=q-w
    for i in range(30):
        x=w+a[:,None]*delta
        n=np.cross(x[t[:,1]]-x[t[:,0]],x[t[:,2]]-x[t[:,0]])
        bad=np.einsum('ij,ij->i',n,n0)<.15*sq
        if not bad.any():break
        a[np.unique(t[bad])]*=.5;a[a<1e-5]=0
    else:raise RuntimeError('guard failed')
    return x,dict(backed_off_vertices=int((a<1).sum()),frozen_vertices=int((a==0).sum()),guard_iterations=i+1)
