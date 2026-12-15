"""Regression for CAD28 CLI: different mesh lengths must survive neighbor checks."""
import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import numpy as np
import trimesh
import build_lower_assembly_CAD28 as cli

class CAD28Regression(unittest.TestCase):
    def test_neighbor_vertices_do_not_replace_candidate(self):
        def arrays(m):return (m.vertices.copy(),m.faces.copy())
        belt=arrays(trimesh.creation.icosphere(subdivisions=1))
        yellow=arrays(trimesh.creation.box())
        self.assertNotEqual(len(belt[0]),len(yellow[0]))
        with tempfile.TemporaryDirectory() as t:
            project=Path(t);old=project/'generated'/'CAD27';prior=project/'generated'/'CAD25'
            old.mkdir(parents=True);prior.mkdir()
            prev={'revision':'CAD25','chest_revision':'CAD22','left_assets':{},'right_assets':{},'chest_asset':'chest','back_asset':'back','fin_assets':{},'cap_assets':{},'assets':{n:{'sha256':'test'} for n in ('chest','back')}}
            source={'revision':'CAD27','back_revision':'CAD25','belt_asset':'belt','yellow_asset':'yellow','assets':{n:{'sha256':'test'} for n in ('belt','yellow')}}
            for folder,manifest in ((old,source),(prior,prev)):
                (folder/'manifest.json').write_text(json.dumps(manifest))
            def load(p,h):return belt if p.stem=='belt' else yellow
            out=project/'generated'/'CAD28'
            with patch.multiple(cli,npz=load,body=lambda p:{'Body_lower':yellow},smooth_belt=lambda v,f:v.copy(),colors=lambda v,f:np.zeros(len(f),np.uint8),audit_lower=lambda *a:{},grid=lambda v,f,lo,shape:np.zeros((1,),bool)),contextlib.redirect_stdout(io.StringIO()):
                cli.main(project,out)
            info=json.loads((out/'manifest.json').read_text())
            for k,expected in (('belt',belt),('yellow',yellow)):
                self.assertEqual(info['lower_refinement'][k]['changed_vertices'],0)
                with np.load(out/(info[k+'_asset']+'.npz')) as asset:
                    np.testing.assert_array_equal(asset['vertices'],expected[0])
                    np.testing.assert_array_equal(asset['faces'],expected[1])
if __name__=='__main__':unittest.main()
