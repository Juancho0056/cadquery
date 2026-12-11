import pytest
import cadquery as cq
from modular_armor.body_original import BodyDesign, build, arm

@pytest.fixture(scope='module')
def parts(): return build()

def test_parts_valid(parts):
    assert len(parts)==15
    assert all(s.isValid() and len(s.Solids())==1 and s.Volume()>0 for s,c in parts.values())

def test_open_base(parts):
    body=parts['Body_upper'][0]
    probe=cq.Solid.makeCylinder(4,20,cq.Vector(0,0,31))
    assert body.intersect(probe).Volume()<1e-5

def test_arm_symmetry():
    a,_,_=arm(BodyDesign(),-1);b,_,_=arm(BodyDesign(),1)
    assert abs(a.Volume()-b.Volume())<1e-4
    assert abs(a.BoundingBox().xmin+b.BoundingBox().xmax)<1e-5
