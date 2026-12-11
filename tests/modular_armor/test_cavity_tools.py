import numpy as np
from modular_armor.cavity_tools import clearance_tool,envelope_screen,aligned_tools,seat_screen

def test_ruled_envelope():
    x=[-2,2];z=[0,5];y=[[3,3],[3,3]]
    for sign in (-1,1):
        s=clearance_tool(x,z,y,sign);assert s.isValid() and abs(s.Volume()-108)<1e-6
    assert envelope_screen(x,z,y,[[0,2,3]])['interpolation_pass']
    assert not envelope_screen(x,z,y,[[0,2,3.5]])['interpolation_pass']

def test_aligned_cut():
    for sign in (-1,1):
        p,d=aligned_tools(2,5,10,sign);assert p.isValid() and d.isValid()
        assert abs(p.BoundingBox().ylen-2.8)<1e-7 and abs(p.BoundingBox().xlen-6.2)<1e-7
        assert abs(p.intersect(d).Volume()-d.Volume())<1e-6

def test_reject_thin_or_discontinuous():
    assert seat_screen([[9.6,10,10,15]],10,0,7)['screen_pass']
    assert not seat_screen([[9.6,10,10,13]],10,0,7)['screen_pass']
    assert not seat_screen([[9.6,10,14,17]],10,0,7)['screen_pass']
    assert not seat_screen([[9.6,10,10,15]],10,0,3)['screen_pass']
