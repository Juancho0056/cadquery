import numpy as np
import pytest
from modular_armor.body_controls import deform,parameters,HEAD,NAMES

def test_baseline():
    v=np.array([[1,2,40],[2,3,55],[3,4,70]],float)
    for name in NAMES:assert np.array_equal(deform(name,v),v)

def test_regional_translation():
    v=np.array([[1,2,40],[2,3,55],[3,4,70]],float)
    p={'neck_height_mm':2,'head_forward_mm':1.5}
    assert np.allclose(deform('Body_upper',v,p)-v,[[0,0,0],[0,-.75,1],[0,-1.5,2]])
    for name in HEAD:assert np.allclose(deform(name,v,p)-v,[0,-1.5,2])
    for name in set(NAMES)-HEAD-{'Body_upper'}:assert np.array_equal(deform(name,v,p),v)

def test_range():
    for bad in ({'neck_height_mm':2.1},{'head_forward_mm':float('nan')},{'unknown':0}):
        with pytest.raises(ValueError):parameters(bad)
