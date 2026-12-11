import numpy as np
from shapely.geometry import box
from modular_armor.measure_frames import channel,U,Y,Z

def test_terminal_sweep_and_nominal_frame():
    levels=np.arange(.1,13.5,.1);center=10.;outer=box(-10,-10,10,10);polys=[]
    for z in levels:
        if z<center+3.1:
            half=3.1 if z<=center else np.sqrt(max(0,3.1**2-(z-center)**2))
            polys.append([outer,box(-half,-1.4,half,1.4)])
        else:polys.append([outer])
    frame,r=channel('test',U,Y,Z,(0,0),13.1,1,levels,polys)
    assert abs(frame.origin[2]-10)<.01 and r['sampled_sweep_pass']

def test_channel_with_blocked_entry():
    levels=np.arange(.1,13.5,.1);outer=box(-10,-10,10,10);polys=[]
    for z in levels:
        if z<13.1:
            half=3.1 if z<=10 else np.sqrt(max(0,3.1**2-(z-10)**2))
            polys.append([outer,box(-half,-1.4,half,1.4)] if z>1 else [outer])
        else:polys.append([outer])
    _,r=channel('test',U,Y,Z,(0,0),13.1,1,levels,polys)
    assert not r['sampled_sweep_pass'] and r['candidate_sweep']['max_overlap_mm2']>0
