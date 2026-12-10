"""HS02 regression: use local licensed reference and separately generated outputs."""
import json
import os
from pathlib import Path

import pytest
for dependency in ('vtk','shapely','scipy','trimesh','lxml'):
    pytest.importorskip(dependency, reason='Install requirements-ironman.txt')
import cadquery as cq
import numpy as np
import trimesh as tm
from scipy.interpolate import RegularGridInterpolator
from shapely.geometry import Polygon, MultiPoint
from capibara_ironman.dorsal import panel, mirror, CAP, TIP
from capibara_ironman.measure import CX, OUTLINE, locator, read_objects
from capibara_ironman.validate import validate, intersections

@pytest.fixture(scope='module')
def output():
    root=os.getenv('IRONMAN_HS02_OUTPUT')
    if not root:pytest.skip('HS02 local exports not supplied')
    return Path(root)

@pytest.fixture(scope='module')
def reference():
    return json.loads(Path(os.environ['IRONMAN_REFERENCE_JSON']).read_text())

def test_planar_panel():
    ip=RegularGridInterpolator(([25.,55.],[-25.,25.]),np.full((2,2),20.))
    s,_,_=panel([(2.,35.),(6.,35.),(6.,40.),(2.,40.)],ip,2.05)
    assert s.isValid() and len(s.Solids())==1
    assert sum(f.geomType()=='PLANE' for f in s.Faces())>=2

def test_step_reimport(output):
    shape=cq.importers.importStep(str(output/'dorsal.step')).val()
    assert shape.isValid() and len(shape.Solids())==1
    assert sum(f.geomType()=='PLANE' for f in shape.Faces())>=65

def test_mesh_reimport(output):
    for name in ('dorsal.stl','Armadura_dorsal_HS02.stl'):
        m=tm.load(output/name)
        assert m.is_volume and m.is_watertight and len(m.split())==1

def test_reference_fit_and_magnets(output,reference):
    r=validate(os.environ['IRONMAN_REFERENCE_3MF'],output/'dorsal.stl',reference)
    assert r['body_overlaps_gt_0_03mm']==0 and r['body_min_gap_y_mm']>=.5
    assert r['missing_body_rays']==0 and r['body_sample_count']>=5000
    for p in r['pockets']:
        assert p['inconclusive_rays']==0 and p['roof_min_mm']>=1.45
        assert abs(p['floor_min_mm']-2.9)<.03 and abs(p['floor_max_mm']-2.9)<.03

def test_four_slot_depths(output,reference):
    mesh=tm.load(output/'dorsal.stl'); loc=locator(mesh.vertices,mesh.faces)
    ip=RegularGridInterpolator((reference['z'],reference['x']),np.array(reference['rear'])+4.5)
    for side in (-1,1):
        for p,h,b,depth in [(CAP,2.45,.48,.85),(TIP,2.05,.42,.75)]:
            _,co,top=panel(mirror(p,side),ip,h,b)
            x,z=Polygon(top).centroid.coords[0]
            y=np.array([x-CX,z-40,1])@co
            hits=intersections(loc,np.array([x,0,z]),np.array([0.,1.,0.]))
            assert len(hits)==2
            assert abs(y-hits[-1]-depth)<.03
            assert hits[-1]-hits[0]>1.5

def test_pelvis_and_hex_clearances(output):
    objs=read_objects(os.environ['IRONMAN_REFERENCE_3MF'])
    plate=MultiPoint(objs[1][0][:,[0,2]]).convex_hull
    m=tm.load(output/'dorsal.stl')
    assert Polygon(OUTLINE).distance(plate)>.20
    assert m.bounds[0,2]-objs[9][0][:,2].max()>.20
