"""CAD11 body-guided analytic shoulder, in assembly mm. Side seats experimental."""
import cadquery as cq
import numpy as np
P={'inner_mouth':[-37,-3.5,62.3],'top_mouth':[-45.48944400282889,0,73.2666569905216],'top_normal':[-.25881904510252074,0,.9659258262890683],'diameter':6.2,'depth':2.95,'side_mouths':[[-31.5,-15.0,60.8],[-31.5,14.65,60.8]]}
def loft(rows):return cq.Solid.makeLoft([cq.Workplane('XY',origin=(0,0,z)).polyline(p).close().val() for z,p in rows],ruled=True)
def outline(x0,x1,y,ch):
    return [(x0,-y*.43),(x0+ch,-y*.78),(x0+ch*2,-y),(x1-1.2,-y),(x1,-y+1.2),(x1,y-1.2),(x1-1.2,y),(x0+ch*2,y),(x0+ch,y*.78),(x0,y*.43)]
def cyl(r,h,p,d):return cq.Solid.makeCylinder(r,h,cq.Vector(*p),cq.Vector(*d))
def prism(points):return cq.Workplane('XZ').polyline(points).close().extrude(30,both=True).val()
def seats():
    return [('inner',P['inner_mouth'],(0,0,-1),4.4,5.0),('top',P['top_mouth'],P['top_normal'],4.5,5.2),('side_negative',P['side_mouths'][0],(0,-1,0),4.0,4.5),('side_positive',P['side_mouths'][1],(0,1,0),4.0,4.5)]
def build(gold=None):
    s=loft([(52.3,outline(-47.5,-29.6,13.8,3.3)),(56.5,outline(-50.3,-27.7,14.1,3.5)),(60.5,outline(-53.8,-26.9,13.1,4.5)),(64.6,outline(-53.1,-25.8,11.4,4.2)),(68.9,outline(-49.8,-25.1,9.1,3.8)),(71.3,outline(-47.5,-24.95,6.6,2.5)),(71.7,outline(-46.8,-25.05,6.,2.2))])
    s=s.cut(prism([(-65,45),(-25,45),(-25,51.8),(-65,61.8)]))
    cavity=loft([(50.5,outline(-49.7,-31.0,11.8,1.6)),(55,outline(-49.7,-31.0,11.6,1.6)),(58.6,outline(-49.6,-31.0,11.1,1.8)),(60.9,outline(-47.9,-31.0,10.4,2.0)),(63.1,outline(-46,-31.0,9.8,2.0))])
    if gold is not None:
        # Rebuild only the existing cavity's lower U-shaped wall.
        # The original outer solid and all subsequent reliefs remain unchanged.
        band=cq.Solid.makeBox(40,40,6.0,cq.Vector(-65,-20,53.5))
        region=cavity.intersect(band)
        # Keep the inboard opening clear; use the actual gold solid as mold.
        region=region.intersect(cq.Solid.makeBox(24,40,6.0,cq.Vector(-65,-20,53.5)))
        # Retain a corridor for axial separation; sampled, not a certified sweep.
        for z in (0,.5,1,1.5,2,3,4,5,6,8,10):
            for dx,dy,dz in ((0,0,0),(.4,0,0),(-.4,0,0),(0,.4,0),(0,-.4,0),(0,0,.4),(0,0,-.4)):
                if region.Volume()>1e-8:
                    region=region.cut(gold.translate((dx,dy,z+dz)))
        if region.Volume()>1e-8:cavity=cavity.cut(region)
    s=s.cut(cavity)
    def el(z,x,rx,ry):return cq.Workplane('XY',origin=(x,.6 if z<63 else .3,z)).ellipse(rx,ry).val()
    relief=cq.Solid.makeLoft([el(*a) for a in [(50,-27,9,8.6),(55,-26,8.4,7.6),(59,-25,6.3,6.3),(63,-25,1.3,5),(66,-24,0.8,4)]],ruled=True)
    s=s.cut(relief)
    for name,p,d,r,h in seats():
        p=np.array(p);d=np.array(d);boss=cyl(r,h,p-h*d,d)
        if s.intersect(boss).Volume()<=0:raise ValueError('Disconnected collar '+name)
        s=s.fuse(boss).clean()
    for name,p,d,r,h in seats():
        p=np.array(p);d=np.array(d);s=s.cut(cyl(3.1,3.35,p+.4*d,-d)).clean()
    if not s.isValid() or len(s.Solids())!=1 or s.Volume()<=0:raise ValueError('Invalid shoulder solid')
    return s
