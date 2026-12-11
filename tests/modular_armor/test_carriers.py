import numpy as np
import pytest
import cadquery as cq
from modular_armor.carriers import CarrierSpec,carrier,positioned_carrier,fixture_holder,spacer,screen_carrier

def test_carrier_geometry():
    s=carrier(); b=s.BoundingBox(); assert s.isValid() and len(s.Solids())==1
    assert np.allclose([b.xlen,b.ylen,b.zlen],[9.4,9.4,4.4])
    tool=cq.Solid.makeCylinder(3.1,2.8); assert s.intersect(tool).Volume()<1e-7
    disk=cq.Solid.makeCylinder(3,2.7,cq.Vector(0,0,.1));assert s.intersect(disk).Volume()<1e-7
    assert abs(s.Volume()-np.pi*(4.7**2*4.4-3.1**2*2.8))<1e-6

def test_frame():
    s=positioned_carrier((1,2,3),(0,-1,0));b=s.BoundingBox();assert np.allclose([b.ymin,b.ymax],[-2.4,2])
    with pytest.raises(ValueError):positioned_carrier((1,2,3),(0,2,0))

def test_fixture():
    h=fixture_holder();assert h.isValid() and len(h.Solids())==1
    assert h.intersect(cq.Solid.makeCylinder(3,2.7,cq.Vector(0,0,1.6))).Volume()<1e-7
    for z in (.4,1,2,3,4,5,6):
        s=spacer(z);assert s.isValid() and abs(s.BoundingBox().zlen-z)<1e-8

def test_screen():
    good=[(0,9,[(12,16)]),(4,9,[(12,16)])]
    assert screen_carrier(good,10,0)['screen_pass']
    assert not screen_carrier([(4,11,[(12,16)])],10,0)['screen_pass']
    assert not screen_carrier([(0,9,[(12,13)])],10,0)['screen_pass']
    assert not screen_carrier([(0,9,[(15,16)])],10,0)['screen_pass']
    assert not screen_carrier([(0,9,[])],10,0)['screen_pass']
