#!/usr/bin/env python3
"""CAD07: body-guided gold extension, top closure and original assembly validation."""
import argparse, hashlib, json, tempfile, shutil
from pathlib import Path
import cadquery as cq
import numpy as np
from cad49_gold_base import build as previous, loft, outline, cyl
from cad07_body_reference import body, armor

def ellipse(z,x,y,rx,ry):
    return cq.Workplane('XY',origin=(x,y,z)).ellipse(rx,ry).val()
def oval_loft(rows,delta=0.0):
    return cq.Solid.makeLoft([ellipse(z,x,y,rx-delta,ry-delta) for z,x,y,rx,ry in rows],ruled=True)
def build(delta=0.0,base=None):
    if base is None:base=previous(delta)
    # Lower the shell only; do NOT translate any seat or the whole union.
    skirt=loft([(39.1,outline(-47.7,-38.0,-9.3,9.0)),
                (40.5,outline(-48.5,-36.2,-9.6,9.5)),
                (42.,outline(-48.4,-35.3,-10.0,9.8)),
                (43.2,outline(-48.5,-34.6,-10.5,10.0))])
    skirt=skirt.cut(oval_loft([(38.6,-33,1,9.3,7.5),
                              (40.5,-33,1,9.4,7.6),(43.8,-32.3,1,9.6,7.4)],delta))
    skirt=skirt.cut(cyl(3.1,3.35,(-44.5,-7.5,38.3),(0,0,1)))
    # Hand clearance: the first unconstrained extension collided with Hand_L.
    skirt=skirt.cut(oval_loft([(38.6,-39.4,3.1,4.9,4.5),
                              (40.8,-39.4,3.1,4.9,4.5),
                              (42.,-39.4,3.1,3.2,3.2),
                              (43.4,-39.4,3.1,2.,2.)]))
    roof=loft([(56.8,outline(-44.6,-34.8,-7.5,7.9)),
               (57.6,outline(-44.7,-33.9,-7.5,7.9)),
               (58.4,outline(-44.3,-33.6,-7.2,7.6))])
    roof=roof.cut(cyl(3.1,3.35,(-37,-3.5,60.9),(0,0,-1)))
    s=base.fuse(skirt,roof).clean()
    if not s.isValid() or len(s.Solids())!=1 or s.Volume()<=0:raise ValueError('Invalid CAD07')
    return s

