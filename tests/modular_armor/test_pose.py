import numpy as np
from modular_armor.pose import candidate

def test_known_transform():
    bc=np.array([[-10,0,0],[10,0,0]]);bn=np.array([[0,1,0],[0,1,0]]);ac=bc+[2,9,4];an=-bn
    r,t,info=candidate(bc,bn,ac,an)
    assert np.allclose(ac@r+t,bc+4.2*bn) and np.allclose(an@r,-bn)
    assert np.linalg.det(r)>0

def test_spread_preserved():
    bc=np.array([[-10,0,0],[10,0,0]]);bn=np.array([[0,1,0],[0,1,0]]);ac=bc+[0,4,0];a=np.deg2rad(10);an=np.array([[np.sin(a),-np.cos(a),0],[-np.sin(a),-np.cos(a),0]])
    r,t,info=candidate(bc,bn,ac,an)
    assert np.isclose(info['min_max_axis_error_deg'],10) and np.allclose((an@r)@(an@r).T,an@an.T)
