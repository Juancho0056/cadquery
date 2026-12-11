import cadquery as cq
from modular_armor.magnets import MagnetSpec,slot_tool,pocket_tool,slot_carrier,circular_carrier
from modular_armor.design import body,armor_panel

def test_dimensions():
    spec=MagnetSpec();s=slot_tool(spec);b=s.BoundingBox();assert abs(b.xlen-2.8)<1e-6 and abs(b.ylen-6.2)<1e-6
    p=pocket_tool(spec).BoundingBox();assert abs(p.xlen-6.2)<1e-6 and abs(p.zlen-2.8)<1e-6

def test_solids():
    for s in (slot_tool(),pocket_tool(),slot_carrier(),circular_carrier(),body(),armor_panel()):assert s.isValid() and len(s.Solids())==1 and s.Volume()>0

def test_slot_fit():
    s=slot_tool();m=cq.Solid.makeCylinder(3,2.7,cq.Vector(-1.35,0,0),cq.Vector(1,0,0))
    for z in (0,-1,-2,-3): assert abs(s.intersect(m.translate(cq.Vector(0,0,z))).Volume()-m.Volume())<1e-5

def test_wall():
    s=MagnetSpec();carrier=slot_carrier(s);b=carrier.BoundingBox();assert abs(b.xlen-(s.gap+2*s.wall))<1e-6
