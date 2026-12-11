import pytest
import cadquery as cq
from modular_armor.body_design_r11c import BodyDesign,build,arm

@pytest.fixture(scope='module')
def parts():return build()

def test_parts(parts):
    assert len(parts)==12
    assert all(s.isValid() and len(s.Solids())==1 and s.Volume()>0 for s,c in parts.values())

def test_base_access(parts):
    upper=parts['Body_upper'][0]
    probe=cq.Solid.makeCylinder(4,20,cq.Vector(0,0,27))
    assert upper.intersect(probe).Volume()<1e-5

def test_shared_waist(parts):
    upper=parts['Body_upper'][0];lower=parts['Body_lower'][0]
    assert abs(upper.BoundingBox().zmin-lower.BoundingBox().zmax)<1e-5
    assert upper.intersect(lower).Volume()<1e-5

def test_face_inlays(parts):
    for name in ('Muzzle','Eye_L','Eye_R'):
        assert parts['Body_upper'][0].intersect(parts[name][0]).Volume()<1e-5
    assert parts['Muzzle'][0].intersect(parts['Nose_mouth'][0]).Volume()<1e-5

def test_arm_symmetry():
    l,*_=arm(BodyDesign(),-1);r,*_=arm(BodyDesign(),1)
    assert abs(l.Volume()-r.Volume())<1e-4
