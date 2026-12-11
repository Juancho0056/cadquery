import numpy as np
from modular_armor.seat_search import screen_pair,optimize_entry

def test_seat_success_and_gap():
    b=[[10,4],[10,4]];s=[[[10.4,16]],[[10.4,16]]]
    r=screen_pair(b,s,[0,4]);assert r['screen_pass'] and abs(r['nominal_gap_mm']-2.1)<1e-8
    assert not screen_pair(b,s,[0,4],gap_limit=1)['screen_pass']

def test_reject_exterior_and_missing():
    b=[[10,4],[10,4]];s=[[[10.4,14]],[[10.4,14]]]
    assert not screen_pair(b,s,[0,4])['flags']['exterior']
    assert not screen_pair(b,[[[10.4,16]],[[np.nan,np.nan]]],[0,4])['screen_pass']

def test_oblique_entry_success():
    r=optimize_entry([[0,0,2,8],[10,10,4,10]],10,7,tolerance=0)
    assert r['screen_pass'] and abs(r['slope']-.2)<1e-8 and abs(r['best_min_axial_wall_mm']-1.6)<1e-8

def test_entry_thin_wall_rejected():
    r=optimize_entry([[0,1,3,7],[9,10,3,7]],10,5)
    assert not r['screen_pass'] and abs(r['best_min_axial_wall_mm']-.6)<1e-8
