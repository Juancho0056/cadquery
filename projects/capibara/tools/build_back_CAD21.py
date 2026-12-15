"""CAD21 independent planar armor plates, fused onto a fitted structural substrate."""
import cadquery as cq
import numpy as np
# Only measured internal sections, seat datums and primitive helpers are reused.
# CAD20's external geometry and build() are not used.
from build_back_CAD20 import ROWS, SEATS, mirror, prism, cyl, HINGE_REFERENCE
OUTLINE=[(-11,30),(-19,32),(-25,42),(-28,49),(-30,55),(-29,60),(-24,67),(-20,73),(-12,76),(-6,72),(6,72),(12,76),(20,73),(24,67),(29,60),(30,55),(28,49),(25,42),(19,32),(11,30)]
RIGHT=[('collar',[(1,70.8),(5.7,70.8),(12,75),(19.3,72),(22.8,66),(15.5,66),(10,61.5),(6,64),(1,66)],2.5),('upper',[(6.8,65),(13,64.5),(16,68),(21.5,66),(23,61),(17,55.5),(12,54.5),(8.5,58.5)],3.2),('wing',[(12.5,53.5),(18,54.8),(24,60),(28.7,55),(26.8,49),(17,44),(11,47)],3.1),('flank',[(11,45.7),(17,42.8),(26,47.5),(22.8,40.5),(18.5,34.5),(12.5,38)],2.2)]
CENTER=[('spine',[(-4.8,61),(4.8,61),(7.1,56.7),(7.1,43),(4.8,39.6),(-4.8,39.6),(-7.1,43),(-7.1,56.7)],4.),('lumbar',[(-17.4,33),(-20.8,37),(-13,40.5),(-7.5,38),(7.5,38),(13,40.5),(20.8,37),(17.4,33),(10.5,30.8),(-10.5,30.8)],2.6)]
MOUTH=2.05
DEPTH=2.95

def substrate(ceiling=False):
    wires=[]
    for z,inner,_ in ROWS:
        xs=np.arange(-36,37,4);iy=np.array(inner[:0:-1]+inner);oy=np.full_like(iy,60.) if ceiling else iy+2.6
        pts=list(zip(xs,iy))+list(zip(xs[::-1],oy[::-1]));wires.append(cq.Workplane('XY',origin=(0,0,z)).polyline(pts).close().val())
    return cq.Solid.makeLoft(wires,ruled=True).intersect(prism(OUTLINE)).clean()

def fitted_plane(poly,height):
    a=np.array(poly);sample=np.vstack([a,a.mean(0),(a+np.roll(a,1,axis=0))/2]);mat=np.column_stack([sample,np.ones(len(sample))]);vals=np.array([np.interp(z,[r[0] for r in ROWS],[np.interp(abs(x),np.arange(0,37,4),r[1]) for r in ROWS])+2.6 for x,z in sample]);coef=np.linalg.lstsq(mat,vals,rcond=None)[0];coef[2]+=max(vals-mat@coef)+height;return coef

def plate(poly,coef,low=None,high=0.,bevel=1.,inset=.12):
    a=np.array(poly,dtype=float);b=a.mean(0)+(a-a.mean(0))*(1-inset)
    def wire(points,off):return cq.Wire.makePolygon([cq.Vector(x,18 if off is None else coef@[x,z,1]+off,z) for x,z in points],close=True)
    return cq.Solid.makeLoft([wire(a,low),wire(a,high-bevel),wire(b,high)],ruled=True)

def build():
    s=substrate();limit=substrate(True);planes={}
    for n,p,h in CENTER+RIGHT+[(n+'_L',mirror(p),h) for n,p,h in RIGHT]:
        coef=fitted_plane(p,h);planes[n]=coef;part=plate(p,coef).intersect(limit).clean()
        if part.Volume()<=0 or s.intersect(part).Volume()<.01:raise ValueError('Disconnected '+n)
        s=s.fuse(part).clean()
        if not s.isValid() or len(s.Solids())!=1:raise ValueError('Invalid '+n)
    for z in [54.3,51.2,48.1,45.0]:
        p=[(-3.8,z),(3.8,z),(3.8,z-1.15),(-3.8,z-1.15)]
        s=s.cut(plate(p,planes['spine'],low=-.85,high=2,bevel=.35,inset=0)).clean()
    for name,sign in [('flank',1),('flank_L',-1)]:
        for z in [42.5,40.0]:
            p=[(17,z-.8),(21.5,z+1.4),(21.2,z+.2),(17,z-2.0)]
            if sign<0:p=mirror(p)
            s=s.cut(plate(p,planes[name],low=-.75,high=2,bevel=.35,inset=0)).clean()
    p=[(13,51.4),(25.4,57.2),(25.7,55.4),(15.6,50),(14,47),(12.7,48.8)]
    gold=[(p,planes['wing']),(mirror(p),planes['wing_L']),([(-5,35.7),(5,35.7),(4.5,34.1),(-4.5,34.1)],planes['lumbar'])]
    neck=[(-9,72),(-5.5,69),(5.5,69),(9,72),(8,73.1),(5,70.7),(-5,70.7),(-8,73.1)]
    c=fitted_plane(neck,4.2);s=s.fuse(plate(neck,c,bevel=.55,inset=.06).intersect(limit)).clean();gold.append((neck,c))
    for p,c in gold[:3]:
        part=plate(p,c,low=-.4,high=.75,bevel=.35,inset=.15)
        if s.intersect(part).Volume()<.01:raise ValueError('Disconnected accent')
        s=s.fuse(part).clean()
    for p,d in SEATS:
        p=np.array(p);d=np.array(d);boss=cyl(4.7,4.75,p+MOUTH*d,d)
        if s.intersect(boss).Volume()<=0:raise ValueError('Disconnected magnet')
        s=s.fuse(boss).clean()
    for p,d in SEATS:
        p=np.array(p);d=np.array(d);s=s.cut(cyl(3.1,3.35,p+(MOUTH-.4)*d,d)).clean()
    if not s.isValid() or len(s.Solids())!=1 or s.Volume()<=0:raise ValueError('Invalid CAD21 back')
    return s,gold
