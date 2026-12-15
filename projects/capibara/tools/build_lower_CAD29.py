import cadquery as cq
import numpy as np
import trimesh
# x bounds, y bounds and corner bevel per horizontal section in assembly coordinates
OUTER=[(-14.55,-30.2,-3.2,-21.5,20.0,4.0),(-13.4,-31.2,-2.7,-22.2,21.1,4.5),(-10.5,-30.8,-3.1,-21.3,20.8,4.5),(-6.0,-28.4,-4.5,-16.7,18.9,3.9),(-2.0,-26.5,-5.5,-12.0,16.3,3.3),(2.0,-25.8,-5.7,-10.2,15.2,2.8),(5.5,-25.6,-5.7,-9.7,14.8,2.5)]
def octagon(x0,x1,y0,y1,c):
 return [(x0+c,y0),(x1-c,y0),(x1,y0+c),(x1,y1-c),(x1-c,y1),(x0+c,y1),(x0,y1-c),(x0,y0+c)]
def loft(rows):
 return cq.Solid.makeLoft([cq.Workplane('XY',origin=(0,0,z)).polyline(octagon(a,b,c,d,e)).close().val() for z,a,b,c,d,e in rows],ruled=True)
# Cavity conservative envelope of original foot, opens fully in +Z. No new magnet or peg.
INNER=[(-1.5,-19.6,-10.0,-2.1,7.8,1.6),(0.,-20.8,-8.8,-3.3,8.9,1.8),(2.,-22.,-7.6,-4.5,10.1,2.),(4.,-22.3,-7.3,-4.8,10.4,2.),(5.5,-22.5,-7.1,-5.,10.6,2.),(12.,-22.5,-7.1,-5.,10.6,2.)]
def boot():
 s=loft(OUTER).cut(loft(INNER)).clean()
 for z,y in [(-10.4,-21.2),(-7.6,-18.3)]:
  p=[(y-4,z-.65),(y+.7,z-.65),(y+1.7,z+.5),(y-4,z+.5)]
  cutter=cq.Workplane('YZ',origin=(-17,0,0)).polyline(p).close().extrude(8,both=True).val()
  s=s.cut(cutter).clean()
 wires=[]
 for z,x0,x1,y in [(-5.9,-23.4,-9.8,-16.58),(-5.2,-23.9,-9.3,-15.76),(-2.6,-22.5,-9.4,-12.70),(-2.1,-21.8,-10.2,-12.12)]:
  p=[(x0,y+.7),(x1,y+.7),(x1,y-.35),(x1-.65,y-.9),(x0+.65,y-.9),(x0,y-.35)]
  wires.append(cq.Workplane('XY',origin=(0,0,z)).polyline(p).close().val())
 plate=cq.Solid.makeLoft(wires,ruled=True)
 if s.intersect(plate).Volume()<.01:raise ValueError('Disconnected instep')
 s=s.fuse(plate).clean()
 if not s.isValid() or len(s.Solids())!=1:raise ValueError('Invalid boot')
 return s

def polygon(q,p):
 x,y=q.T;out=np.zeros(len(q),bool)
 for a,b in zip(p,np.roll(p,1,axis=0)):
  if abs(b[1]-a[1])<1e-12:continue
  out^=((a[1]>y)!=(b[1]>y))&(x<(b[0]-a[0])*(y-a[1])/(b[1]-a[1])+a[0])
 return out
PANELS=[[(-10.4,21.3),(10.4,21.3),(8.1,17.8),(-8.1,17.8)],[(12.8,22.0),(24.1,25.0),(24.0,21.5),(14.1,18.6)]]
def belt_colors(v,f):
 m=trimesh.Trimesh(v,f,process=False);q=m.triangles_center;n=m.face_normals
 p=q[:,[0,2]];side=PANELS[1];gold=polygon(p,PANELS[0])|polygon(p,side)|polygon(p,[(-x,z) for x,z in side]);gold&=(q[:,1]<-12)&(n[:,1]<-.35)
 from build_lower_CAD28 import colors as prior_colors
 gold|=prior_colors(v,f).astype(bool)
 return gold.astype(np.uint8)

def boot_colors(v,f):
 m=trimesh.Trimesh(v,f,process=False);q=m.triangles_center;x,y,z=q.T
 base=np.interp(z,[-5.9,-5.2,-2.6,-2.1],[-16.58,-15.76,-12.70,-12.12]);lo=np.interp(z,[-5.9,-5.2,-2.6,-2.1],[-23.4,-23.9,-22.5,-21.8]);hi=np.interp(z,[-5.9,-5.2,-2.6,-2.1],[-9.8,-9.3,-9.4,-10.2]);return ((z>=-5.9-1e-5)&(z<=-2.1+1e-5)&(x>=lo-1e-5)&(x<=hi+1e-5)&(y<base-.2)).astype(np.uint8)
