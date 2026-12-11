import numpy as np
import pytest
from modular_armor.assembly_audit import rigid_indexed,register_revision,pair_metrics,rotations

def test_indexed_rigid_transform():
    a=np.random.default_rng(42).normal(size=(100,3));r=np.array([[0,1,0],[-1,0,0],[0,0,1]]);t=np.array([2,4,5]);rr,tt,e=rigid_indexed(a,a@r+t);assert np.allclose(rr,r) and np.allclose(tt,t) and e<1e-8
    with pytest.raises(ValueError):rigid_indexed(a,a*np.array([-1,1,1]))

def test_revision_registration():
    a=np.random.default_rng(42).uniform(size=(300,3))*[4,7,9];r=list(rotations())[8];b=a@r+[3,4,5];rr,tt,info=register_revision(a,b);assert np.allclose(a@rr+tt,b) and info['matched_vertex_fraction']==1

def test_pair_geometry():
    assert pair_metrics([0,0,0],[1,0,0],[4,0,0],[-1,0,0])['screen_pass']
    assert not pair_metrics([0,0,0],[1,0,0],[4,0,0],[1,0,0])['screen_pass']
    assert not pair_metrics([0,0,0],[1,0,0],[4,1,0],[-1,0,0])['screen_pass']
