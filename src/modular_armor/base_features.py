"""Native base interface tools, mm."""
import cadquery as cq

def tapered_socket(x,y,base_z,opening=12.42,top=8.23,depth=2.7):
    wires=[cq.Workplane('XY',origin=(x,y,z)).rect(w,w).val() for z,w in [(base_z-1,opening),(base_z,opening),(base_z+depth,top)]]
    return cq.Solid.makeLoft(wires,ruled=True).clean()

def magnetic_channel(x,y,base_z,seat_z,width=6.2,gap=2.8):
    if seat_z<=base_z: raise ValueError('seat must be above base')
    stem=cq.Solid.makeBox(width,gap,seat_z-base_z+1,cq.Vector(x-width/2,y-gap/2,base_z-1))
    end=cq.Solid.makeCylinder(width/2,gap,cq.Vector(x,y-gap/2,seat_z),cq.Vector(0,1,0))
    return stem.fuse(end).clean()

def apply_features(outer,tools):
    result=outer.cut(*tools).clean()
    if not result.isValid() or len(result.Solids())!=1 or not 0<result.Volume()<outer.Volume():raise ValueError('Invalid result')
    return result
