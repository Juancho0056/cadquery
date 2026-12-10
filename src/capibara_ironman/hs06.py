"""Fixed compact dorsal HS06; hand-authored macro planes, cavity from measured body.
Coordinates mm; rear +Y, up +Z. No hinges, no inherited exterior mesh.
"""
import json, sys, math
from pathlib import Path
import cadquery as cq
import numpy as np
from scipy.spatial import ConvexHull
from shapely.geometry import Polygon
from .dorsal import wire, envelope, sample_polygon
from .measure import CX

# Symmetric perimeter: shoulders, side flanks, lower wings and hexagonal clearance.
RIGHT=[(0,50.5),(2.5,50.5),(3.8,53.2),(8.2,53.2),(13.4,51.4),(17.2,47.4),(20.5,42.3),(22.4,37.8),(19.8,36.4),(18.0,32.5),(15.4,27.1),(13.4,25.2),(8.1,25.2),(8.1,28.9),(5.7,32.75),(0,32.75)]
OUTLINE=[(CX+x,z) for x,z in RIGHT]+[(CX-x,z) for x,z in RIGHT[-2:0:-1]]
# Authored outer red hull, not a resampling of the body. Four horizontal stations.
STATIONS=[(24,[25.6,25.6,23.3,17.6,13.0]),(34,[25.1,25.0,22.7,16.7,13.0]),(44,[22.8,22.6,19.3,13.4,10.8]),(54,[19.5,19.3,15.7,13.0,12.0])]
XS=[0,7,14,20,25]
MAIN=[(3.7,49.4),(7.1,51.1),(11.5,49.9),(14.1,46.5),(12.9,42.5),(9.7,36.6),(6.4,38.2),(4.5,43.1)]
SIDE=[(15.0,45.8),(17.3,44.3),(20.1,39.9),(18.5,36.9),(16.1,31.5),(12.8,30.2),(12.5,32.5),(15.3,39.3)]
CAP=[(3.7,50.2),(7.0,52.5),(10.8,52.0),(12.9,50.6),(11.5,49.0),(7.0,50.0)]
TIP=[(17.7,45.1),(19.9,42.2),(21.4,39.0),(19.7,38.6),(17.0,42.0)]
LOWER=[(9.0,29.1),(12.0,30.0),(15.0,28.5),(13.3,26.0),(9.0,26.0)]
SPINE=[(-1.9,49.5),(1.9,49.5),(2.5,43.8),(3.0,40.0),(5.0,37.3),(3.2,34.2),(-3.2,34.2),(-5.0,37.3),(-3.0,40.0),(-2.5,43.8)]

def hull_solid():
    pts=[]
    for z,ys in STATIONS:
        for x,y in zip(XS,ys):
            for sign in ({1} if x==0 else {-1,1}):pts.append((CX+sign*x,y,z))
        for x in (-25,25):pts.append((CX+x,-30,z))
    pts=np.array(pts);h=ConvexHull(pts);faces=[]
    for tri,eq in zip(h.simplices,h.equations):
        p=pts[tri]
        if np.dot(np.cross(p[1]-p[0],p[2]-p[0]),eq[:3])<0:p=p[::-1]
        faces.append(cq.Face.makeFromWires(wire(p)))
    solid=cq.Solid.makeSolid(cq.Shell.makeShell(faces)).clean()
    assert solid.isValid() and solid.Volume()>0
    return solid,h.equations

def rear_hull(points,eq):
    e=eq[eq[:,1]>1e-8]
    return np.min(-(points[:,0,None]*e[:,0]+points[:,1,None]*e[:,2]+e[:,3])/e[:,1],axis=1)

def plate(p,eq,slope,rise,bevel):
    p=np.asarray(p,float);poly=Polygon(p);assert poly.is_valid
    s=sample_polygon(p);a,b=slope
    c=float(np.max(rear_hull(s,eq)-a*(s[:,0]-CX)-b*(s[:,1]-40)))+rise
    co=np.array([a,b,c]); q=np.array(poly.buffer(-bevel,join_style=2).exterior.coords[:-1]);assert len(q)==len(p),(len(q),len(p))
    if np.sign(Polygon(p).exterior.is_ccw-.5)!=np.sign(Polygon(q).exterior.is_ccw-.5):q=q[::-1]
    q=np.roll(q,-np.argmin(np.linalg.norm(q-p[0],axis=1)),axis=0)
    def top(v):return np.c_[v[:,0]-CX,v[:,1]-40,np.ones(len(v))]@co
    rings=[wire([(x,-15,z) for x,z in p]),wire([(x,y-.82,z) for (x,z),y in zip(p,top(p))]),wire([(x,y,z) for (x,z),y in zip(q,top(q))])]
    solid=cq.Solid.makeLoft(rings,ruled=True).clean();assert solid.isValid()
    return solid,co,q

def build(ref):
    body,eq=hull_solid();clip=cq.Solid.extrudeLinear(wire([(x,-30,z) for x,z in OUTLINE]),[],cq.Vector(0,85,0));body=body.intersect(clip).clean()
    inner=envelope(np.array(ref['x']),np.array(ref['z']),np.array(ref['rear']))
    details=[];gold=[];caps=[]
    for sign in (-1,1):
        for name,p,a,b,rise,bevel in [('main',MAIN,-.38,-.32,1.50,.58),('side',SIDE,-.90,-.34,1.25,.46),('cap',CAP,-.40,-.60,2.0,.35),('tip',TIP,-.95,-.46,1.35,.30)]:
            footprint=[(CX+sign*x,z) for x,z in p];s,co,q=plate(footprint,eq,(sign*a,b),rise,bevel);details.append(s);gold.append({'name':name,'polygon':q.tolist(),'plane':co.tolist(),'footprint':footprint});
            if name in ('cap','tip'):caps.append((name,co,q))
    for sign in (-1,1):
        s,co,q=plate([(CX+sign*x,z) for x,z in LOWER],eq,(sign*-.42,-.16),.65,.30);details.append(s)
    s,co,q=plate([(CX+x,z) for x,z in SPINE],eq,(0.,-.28),.85,.48);details.append(s);spine_plane=co
    shape=body.fuse(*details).intersect(clip).clean().cut(inner).clean()
    assert shape.isValid() and len(shape.Solids())==1
    for z,w in [(36.2,2.1),(37.6,2.65)]:
        p=np.array([(CX-w,z-.30),(CX+w,z-.30),(CX+w,z+.30),(CX-w,z+.30)])
        y=np.c_[p[:,0]-CX,p[:,1]-40,np.ones(4)]@spine_plane
        tool=cq.Solid.extrudeLinear(wire([(x,d-.45,z) for (x,z),d in zip(p,y)]),[],cq.Vector(0,2,0))
        before=shape.Volume();shape=shape.cut(tool).clean();assert before-shape.Volume()>.8
    for mag in ref['magnets']:
        c=np.array(mag['center']);n=np.array(mag['normal']);tool=cq.Solid.makeCylinder(3.4,4.9,cq.Vector(*(c-2*n)),cq.Vector(*n));shape=shape.cut(tool).clean()
    assert shape.isValid() and len(shape.Solids())==1
    return shape,gold

def main():
    ref=json.loads(Path(sys.argv[1]).read_text());out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True);shape,gold=build(ref)
    cq.exporters.export(shape,str(out/'dorsal.step'));cq.exporters.export(shape,str(out/'dorsal.stl'),tolerance=.018,angularTolerance=.10)
    (out/'panels.json').write_text(json.dumps(gold,indent=2));print('VALID',shape.Volume(),len(shape.Faces()),sum(f.geomType()=='PLANE' for f in shape.Faces()),flush=True)
if __name__=='__main__':main()
