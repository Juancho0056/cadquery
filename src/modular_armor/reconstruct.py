"""Measured contour reconstruction. Native CAD outer contour only, mm."""
import numpy as np, trimesh as tm, cadquery as cq
from shapely.geometry import Polygon, LineString, Point
from pathlib import Path
import json, argparse

def contour(mesh,z):
    sec=mesh.section([0,0,1],[0,0,z])
    if sec is None: raise ValueError(f'No section {z}')
    loops=[Polygon(l[:,:2]).buffer(0) for l in sec.discrete if len(l)>3]
    poly=max(loops,key=lambda p:p.area)
    return poly if poly.geom_type=='Polygon' else max(poly.geoms,key=lambda p:p.area)

def measure(mesh, step=.5, count=192):
    z0,z1=mesh.bounds[:,2]; zs=np.r_[z0+.002,np.arange(z0+step,z1-.15,step),z1-.002]
    profiles=[]
    for z in zs:
        # Avoid degeneracies when a plane crosses a source vertex. Choose the
        # median area among nearby sections, preserving the actual sampled Z.
        offsets=[0.] if z-z0<.03 or z1-z<.03 else [-.013,0.,.013]
        options=[(float(z+d),contour(mesh,z+d)) for d in offsets]
        zz,poly=sorted(options,key=lambda pair:pair[1].area)[len(options)//2]
        from shapely.geometry.polygon import orient
        poly=orient(poly,sign=1.)
        line=LineString(poly.exterior.coords);cx=poly.centroid.x
        hit=poly.boundary.intersection(LineString([(cx,poly.bounds[1]-1),(cx,poly.bounds[3]+1)]))
        hs=list(hit.geoms) if hasattr(hit,'geoms') else [hit]
        pts=[p for p in hs if p.geom_type=='Point']; anchor=max(pts,key=lambda p:p.y) if pts else Point(poly.exterior.coords[np.argmax(np.array(poly.exterior.coords)[:,1])]);start=line.project(anchor)
        ps=np.array([line.interpolate((start+line.length*i/count)%line.length).coords[0] for i in range(count)])
        profiles.append({'z':zz,'points':ps.tolist()})
    return profiles

def build(profiles):
    wires=[]
    for row in profiles:
        edge=cq.Edge.makeSpline([cq.Vector(x,y,row['z']) for x,y in row['points']],periodic=True)
        wires.append(cq.Wire.assembleEdges([edge]))
    s=cq.Solid.makeLoft(wires,ruled=True).clean()
    if not s.isValid() or len(s.Solids())!=1:raise ValueError('Invalid reconstruction')
    return s

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source');p.add_argument('out');p.add_argument('--step',type=float,default=.5);p.add_argument('--count',type=int,default=192);a=p.parse_args();out=Path(a.out);out.mkdir(exist_ok=True,parents=True)
    m=tm.load(a.source);rows=measure(m,a.step,a.count);(out/'profiles.json').write_text(json.dumps(rows));print('profiles',len(rows),flush=True)
    s=build(rows);print('solid',s.Volume(),len(s.Faces()),flush=True);cq.exporters.export(s,str(out/'Body_outer_R11D.step'));cq.exporters.export(s,str(out/'Body_outer_R11D.stl'),tolerance=.045,angularTolerance=.18)
