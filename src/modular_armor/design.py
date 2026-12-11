"""Editable templates for NEW designs, not reconstruction of an imported mesh."""
from dataclasses import dataclass
import cadquery as cq
from .magnets import MagnetSpec,pocket_tool

@dataclass(frozen=True)
class BodySpec:
    sections: tuple=((0,24,19),(12,28,23),(30,26,21),(42,19,16),(54,20,18),(68,14,13),(74,4,4))

def body(spec=BodySpec()):
    wires=[cq.Workplane('XY').workplane(offset=z).ellipse(x,y).val() for z,x,y in spec.sections]
    return cq.Solid.makeLoft(wires,ruled=False).clean()

def armor_panel(width=24,height=22,depth=5,bevel=1,magnet=MagnetSpec()):
    if min(width,height)<=2*(magnet.width/2+magnet.wall) or depth<magnet.gap+magnet.wall:raise ValueError('Insufficient material')
    p=cq.Workplane('XY').rect(width,height).extrude(depth).edges('|Z').chamfer(bevel).faces('>Z').edges().chamfer(.5).val()
    return p.cut(pocket_tool(magnet)).clean()
