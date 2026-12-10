import os, re, zipfile
from pathlib import Path
import pytest
for dependency in ('vtk','shapely','scipy','trimesh','lxml'):
    pytest.importorskip(dependency, reason='Install requirements-ironman.txt')
import cadquery as cq
import trimesh as tm
from capibara_ironman.validate_pelvis import check

@pytest.fixture(scope='module')
def output():
    root=os.getenv('IRONMAN_HS03_OUTPUT')
    if not root:pytest.skip('HS03 local exports not supplied')
    return Path(root)

def test_cad_plates(output):
    solids=cq.importers.importStep(str(output/'placas_exteriores_HS03.step')).val().Solids()
    assert len(solids)==3 and all(s.isValid() and sum(f.geomType()=='PLANE' for f in s.Faces())>=2 for s in solids)

def test_pelvis_and_magnets(output):
    r=check(os.environ['IRONMAN_HS02_MONTAGE'],output)
    assert r['closed'] and r['components']==1 and r['inner_changed_intervals']==0
    assert all(m['max_interval_delta_mm']<.01 for m in r['magnets'])
    assert r['max_overlap_mm2']<.005 and r['dorsal_pelvis_vertical_gap_mm']>.2

def test_montage_and_print_mesh(output):
    pattern=rb'(<object id="9"[^>]*>)<mesh>.*?</mesh>(</object>)'
    def rest(p):
        with zipfile.ZipFile(p) as z:
            assert z.testzip() is None
            return re.sub(pattern,b'',z.read('3D/3dmodel.model'),flags=re.S)
    assert rest(os.environ['IRONMAN_HS02_MONTAGE'])==rest(output/'Capibara_IronMan_HS03_montaje.3mf')
    mesh=tm.load(output/'Carcasa_pelvica_HS03.stl')
    assert mesh.is_volume and len(mesh.split())==1
    with zipfile.ZipFile(output/'Carcasa_pelvica_HS03.3mf') as z:assert z.testzip() is None
