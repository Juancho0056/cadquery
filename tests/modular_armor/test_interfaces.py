import numpy as np
import pytest
from modular_armor.interfaces import InterfaceFrame,pairing
from modular_armor.body_frames import arm_frames

def test_reject_nonorthogonal():
    with pytest.raises(ValueError):InterfaceFrame((0,0,0),(1,0,0),(1,0,0))

def test_transformed_disk_and_slot():
    f=InterfaceFrame((10,20,30),(0,1,0),(0,0,1));d=f.disk();s=f.slot()
    assert np.allclose(d.Center().toTuple(),f.origin,atol=1e-7)
    assert abs(s.intersect(d).Volume()-d.Volume())<1e-6
    assert abs(d.BoundingBox().ylen-2.7)<1e-6

def test_pairing_and_rejection():
    a=InterfaceFrame((0,0,0),(1,0,0),(0,0,1))
    b=InterfaceFrame((4,0,0),(-1,0,0),(0,0,1));r=pairing(a,b)
    assert r['geometry_pass'] and abs(r['nominal_face_gap_mm']-1.3)<1e-6
    assert not pairing(a,InterfaceFrame((4,1,0),(-1,0,0),(0,0,1)))['geometry_pass']
    assert not pairing(a,InterfaceFrame((4,0,0),(1,0,0),(0,0,1)))['geometry_pass']
    assert not pairing(a,InterfaceFrame((2,0,0),(-1,0,0),(0,0,1)))['geometry_pass']

def test_body_symmetry():
    l,r=arm_frames().values();assert abs(l.origin[0]+r.origin[0]-82.282)<1e-8
    assert np.allclose(l.origin[1:],r.origin[1:])
    for f in (l,r):assert f.slot().isValid() and abs(f.slot().intersect(f.disk()).Volume()-f.disk().Volume())<1e-6
