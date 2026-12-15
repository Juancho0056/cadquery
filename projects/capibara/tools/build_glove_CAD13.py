"""Independent CAD13 glove, local tilted connector coordinates, in mm."""
import cadquery as cq
import numpy as np
P={'origin':(-49.,0.,25.15),'slope':.175,'collar_radius':5.45,'mouth_offset':-.2,'bore_radius':3.1,'bore_depth':2.95,'key_center':5.76,'key_width':2.08,'key_length':3.7,'key_top':1.0}
normal=cq.Vector(.175,0,1).normalized();xd=cq.Vector(1,0,-.175).normalized()
plane=cq.Plane(origin=cq.Vector(*P['origin']),xDir=xd,normal=normal)
def outline(x0,x1,y0,y1,c):
    return [(x0,y0+c),(x0+c,y0),(x1-c,y0),(x1,y0+c),(x1,y1-c),(x1-c,y1),(x0+c,y1),(x0,y1-c)]
def loft(rows):
    return cq.Solid.makeLoft([cq.Workplane(plane).workplane(offset=z).polyline(outline(x0,x1,y0,y1,c)).close().val() for z,x0,x1,y0,y1,c in rows],ruled=True)
def build():
    palm=loft([(-8.2,-10.6,6.9,-8.8,8.8,.9),(-5.5,-11.05,7.4,-9,9,.7),(-3.3,-10.2,7.05,-8.8,8.8,.9),(-2.75,-9.6,6.7,-8.3,8.3,.9)])
    fingers=loft([(-20.6,-4.4,-1.7,-8.75,8.75,.55),(-19.9,-6.4,-1.5,-8.95,8.95,.7),(-16.5,-9.35,-3.4,-9,9,.6),(-12.5,-10.65,-5.15,-9,9,.65),(-7,-10.7,-4.6,-8.9,8.9,.65)])
    thumb=loft([(-14.2,2.8,5.8,-8.2,-2.9,.6),(-13.4,2.3,6.2,-8.6,-2.5,.65),(-10.1,2.7,7.1,-8.85,-2.15,.65),(-7,2.1,7.15,-8.85,-2.0,.75)])
    s=palm.fuse(fingers,thumb).clean()
    for y in (-4.5,0,4.5):
        cut=cq.Workplane(plane).workplane(offset=-22).center(-5.5,y).rect(15,.48).extrude(7.5).val()
        s=s.cut(cut).clean()
    collar=cq.Workplane(plane).workplane(offset=-3.25).circle(P['collar_radius']).extrude(3.05).val()
    key=cq.Workplane(plane).workplane(offset=-3.1).center(P['key_center'],0).rect(P['key_width'],P['key_length']).extrude(4.1).val()
    s=s.fuse(collar,key).clean()
    bore=cq.Workplane(plane).workplane(offset=P['mouth_offset']+.4).circle(P['bore_radius']).extrude(-(P['bore_depth']+.4)).val()
    s=s.cut(bore).clean()
    if not s.isValid() or len(s.Solids())!=1 or s.Volume()<=0:raise ValueError('Invalid glove solid')
    return s
