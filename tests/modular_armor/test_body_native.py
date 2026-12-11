import numpy as np
import cadquery as cq
import pytest
from modular_armor.body_native import BodyProfile,loft,inset_profiles,hollow_body,rear_seat

def profiles():
    a=np.linspace(0,2*np.pi,16,endpoint=False)
    return [BodyProfile(z,tuple(zip(r*np.cos(a),r*np.sin(a)))) for z,r in [(0,12),(5,12),(10,12),(15,10),(20,7),(23,3)]]

def test_native_loft_and_cavity():
    p=profiles();q=inset_profiles(p,wall=2,roof_start=10,roof_end=18);outer,inner,s=hollow_body(p,q)
    assert s.isValid() and len(s.Solids())==1 and s.Volume()<outer.Volume()
    assert s.BoundingBox().zmin==pytest.approx(0,abs=1e-6)
    assert s.intersect(cq.Solid.makeCylinder(1,5,cq.Vector(0,0,0))).Volume()<1e-6

def test_profile_rejected():
    with pytest.raises(ValueError):BodyProfile(0,((0,0),(1,0)))
    with pytest.raises(ValueError):loft(profiles()[::-1])

def test_interior_seat_and_access():
    outer=cq.Solid.makeBox(30,24,30,cq.Vector(-15,-12,0));inner=cq.Solid.makeBox(24,18,28,cq.Vector(-12,-9,-1));s=outer.cut(inner)
    result,disk,_=rear_seat(s,outer,0,12,10.4)
    assert result.isValid() and len(result.Solids())==1
    assert result.cut(outer).Volume()<1e-6
    sweep=cq.Solid.makeCylinder(3,8.7,cq.Vector(0,10.4-8.7,12),cq.Vector(0,1,0))
    assert result.intersect(sweep).Volume()<1e-5
