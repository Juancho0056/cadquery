"""CAD22 chest, original projected silhouette and independently constructed CAD plates, mm."""
import cadquery as cq
import numpy as np
# z, inner and outer y at x=0,4,...32; measured body and original chest sections, regularized
ROWS=[(24,[-34.5,-34.3,-33.8,-33,-31,-29,-26,-22,-18],[-36.7,-36.6,-36,-35.5,-34,-32,-29,-26,-22]),(26,[-34.5,-34,-33.2,-32.2,-30.7,-28.6,-26,-23,-19],[-36.8,-36.8,-36.4,-35.5,-34,-32,-29,-26,-22]),(30,[-34.3,-34.1,-33.6,-32.7,-31.3,-29.3,-26.5,-23,-19],[-37,-37,-36.8,-36,-34.2,-32.1,-29.2,-26,-22]),(34,[-34.2,-34,-33.6,-32.8,-31.5,-29.7,-27,-23.4,-19],[-37,-37,-36.8,-36.5,-35.2,-32.5,-29.6,-26,-22]),(38,[-33.6,-33.5,-33.2,-32.5,-31.4,-29.7,-27,-23.4,-19],[-36.7,-37.2,-37,-36.5,-35.1,-32.7,-29.8,-26.3,-22]),(42,[-32.5,-32.5,-32.3,-31.8,-30.9,-29.2,-26.6,-22.5,-19],[-36.5,-36.5,-36,-35.9,-34.9,-32.8,-29.6,-26,-22]),(46,[-31,-31,-31,-30.6,-29.8,-28.1,-25.2,-21,-18.5],[-35.7,-35.7,-35.6,-35.2,-33.7,-31.8,-28.8,-24.8,-21.2]),(50,[-29.4,-29.4,-29.5,-29.2,-28.3,-26.5,-23.1,-19.5,-18.2],[-34.7,-34.7,-34.5,-33.8,-32.2,-30.2,-27.4,-24.1,-21]),(54,[-28.1,-28.1,-28.1,-27.7,-26.4,-24.2,-20.8,-18.8,-18],[-33.1,-33.1,-32.8,-32.1,-30.5,-28.5,-25.5,-23,-21]),(57,[-28,-28,-27.6,-26.8,-25,-22.2,-20,-18.5,-18],[-32.6,-32.4,-31.9,-30.7,-28.7,-27.1,-24.8,-22.6,-21]),(60,[-29.6,-29.4,-28.4,-26.7,-24,-21,-19.6,-18.4,-18],[-33,-32.9,-32,-30.3,-28.2,-25.7,-23.5,-22,-21])]
OUTLINE=[(-19,25),(-20,29),(-28.5,35),(-29,40),(-30,44),(-29,47),(-29.8,50),(-24,59),(-12,55),(-8,55),(-5,52.5),(5,52.5),(8,55),(12,55),(24,59),(29.8,50),(29,47),(30,44),(29,40),(28.5,35),(20,29),(19,25),(11,24),(-11,24)]
OUTLINE=[(x+(1 if x>0 else -1)*min(2.,max(0.,(abs(x)-19)*.25)),z) for x,z in OUTLINE]
SEATS=[([-8.886715876866646,-28.186184872024143,43.52931788456913],[-.07297479421910118,-.9501281242151168,.30320162760800534]),([8.886715876866646,-28.18618487202415,43.529317884569124],[.07297479421910107,-.9501281242151154,.3032016276080097])]
PECT=[(8.8,46.6),(12.5,53.2),(23.4,57.4),(28.2,50.1),(15.4,39.5),(10.1,43.2)]
BAND=[(15.7,38.5),(28.1,48.5),(28.4,45.3),(16.5,35.3),(12.4,36.6)]
LOW=[(16.8,34.5),(28.4,43.6),(27.4,36.2),(20.0,30.7),(16.3,31.6)]
ABS=[[(-11.3,33.8),(11.3,33.8),(14.4,31),(13.4,28.6),(-13.4,28.6),(-14.4,31)],[(-12.6,27.9),(12.6,27.9),(13,25.9),(-13,25.9)]]
ARROWS=[[(x+dx,z+dz) for dx,dz in [(-1.45,0),(.25,2),(1.2,1.45),(-.05,0),(1.2,-1.45),(.25,-2)]] for x,z in [(15.4,47.3),(19.1,49.1)]]
MOUTH=1.95
DEPTH=2.85
def mirror(p):return [(-x,z) for x,z in p[::-1]]
def prism(p):return cq.Workplane('XZ').polyline(p).close().extrude(70,both=True).val()
def cyl(r,h,p,d):return cq.Solid.makeCylinder(r,h,cq.Vector(*p),cq.Vector(*d))
def shell(extra=0):
    wires=[]
    for z,inner,outer in ROWS:
        xs=np.arange(-32,33,4);iy=inner[:0:-1]+inner;oy=np.array(outer[:0:-1]+outer)-extra
        points=list(zip(xs,iy))+list(zip(xs[::-1],oy[::-1]));wires.append(cq.Workplane('XY',origin=(0,0,z)).polyline(points).close().val())
    return cq.Solid.makeLoft(wires,ruled=True).intersect(prism(OUTLINE)).clean()
def hexwire(r,o):
    pts=[]
    for t in np.arange(6)*np.pi/3:
        x=r*np.cos(t);z=46+r*np.sin(t);pts.append(cq.Vector(x,-36.8+.34*(z-46)-o,z))
    return cq.Wire.makePolygon(pts,close=True)
def hexloft(rows):return cq.Solid.makeLoft([hexwire(r,o) for r,o in rows],ruled=True)
def build():
    s=shell()
    for polys,h in [([PECT,mirror(PECT)],1.05),([BAND,mirror(BAND),LOW,mirror(LOW)],.70),(ABS,1.1),(ARROWS+[mirror(p) for p in ARROWS],1.55)]:
        layer=shell(h)
        for p in polys:s=s.fuse(layer.intersect(prism(p))).clean()
    for rows in [[(8.7,-4),(8.7,.35),(7.9,1.3)],[(7.1,1),(7.1,1.65),(6.2,2.15)],[(5.2,1.9),(5.2,2.35),(4.8,2.65)]]:s=s.fuse(hexloft(rows)).clean()
    for p,d in SEATS:
        p=np.array(p);d=np.array(d);boss=cyl(4.7,4.5,p+MOUTH*d,d)
        if s.intersect(boss).Volume()<=0:raise ValueError('disconnected seat')
        s=s.fuse(boss).clean()
    for p,d in SEATS:
        p=np.array(p);d=np.array(d);s=s.cut(cyl(3.1,3.25,p+(MOUTH-.4)*d,d)).clean()
    if not s.isValid() or len(s.Solids())!=1:raise ValueError('invalid CAD22 chest')
    return s
