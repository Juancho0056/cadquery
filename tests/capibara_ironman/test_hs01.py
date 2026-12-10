import json, os
from pathlib import Path
import pytest
for dependency in ('vtk','shapely','scipy','trimesh','lxml'):
    pytest.importorskip(dependency, reason='Install requirements-ironman.txt for armor tests')
import cadquery as cq
import numpy as np
import trimesh as tm
from scipy.interpolate import RegularGridInterpolator
from capibara_ironman.dorsal import panel
from capibara_ironman.validate import validate

def test_panel_has_planar_crown_and_one_solid():
    ip=RegularGridInterpolator(([25.,55.],[-25.,25.]),np.full((2,2),20.))
    s,_,_=panel([(2.,35.),(6.,35.),(6.,40.),(2.,40.)],ip,1.3)
    assert s.isValid() and len(s.Solids())==1
    assert sum(f.geomType()=='PLANE' for f in s.Faces())>=2

@pytest.fixture(scope='module')
def output():
    root=os.getenv('IRONMAN_HS_OUTPUT')
    if not root:pytest.skip('local reference/export files not supplied')
    return Path(root)

def test_step_reimport(output):
    shape=cq.importers.importStep(str(output/'dorsal.step')).val()
    assert shape.isValid() and len(shape.Solids())==1 and shape.Volume()>0
    assert sum(f.geomType()=='PLANE' for f in shape.Faces())>=50

def test_mesh_reimport(output):
    for name in ('dorsal.stl','Armadura_dorsal_HS01.stl'):
        m=tm.load(output/name);assert m.is_volume and m.is_watertight and len(m.split())==1

def test_reference_fit_and_magnets(output):
    source=os.environ['IRONMAN_REFERENCE_3MF'];ref=json.loads(Path(os.environ['IRONMAN_REFERENCE_JSON']).read_text())
    r=validate(source,output/'dorsal.stl',ref)
    assert r['body_overlaps_gt_0_03mm']==0 and r['body_min_gap_y_mm']>=.5
    assert r['missing_body_rays']==0 and r['body_sample_count']>=5000
    for p in r['pockets']:
        assert p['inconclusive_rays']==0 and p['roof_min_mm']>=1.45
        assert abs(p['floor_min_mm']-2.9)<.03 and abs(p['floor_max_mm']-2.9)<.03
