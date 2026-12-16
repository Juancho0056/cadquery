"""Synthetic regression checks for CAD35, no master or generated files needed.

Run with: py projects/capibara/tools/test_head_CAD35.py
Requires the existing CAD dependencies. The boolean roundtrip is skipped
if manifold3d is unavailable; synthetic results never approve the real helmet.
"""
import unittest
from unittest.mock import patch
import numpy as np
import trimesh
import build_head_assembly_CAD35 as cad


def slab(x,y,z):
    m=trimesh.creation.box(extents=[14,2,14])
    m.apply_translation([x,y,z])
    return m


class TestCAD35(unittest.TestCase):
    def setUp(self):
        self.mask=slab(22,-29,84)
        self.helmet=slab(22,-22,84)
        self.ml=cad.locator((self.mask.vertices,self.mask.faces))
        self.hl=cad.locator((self.helmet.vertices,self.helmet.faces))

    def test_supported_boss(self):
        p=cad.site(self.ml,self.hl,22,84)
        self.assertIsNotNone(p)
        self.assertAlmostEqual(p['face_gap'],.7,places=4)
        self.assertGreaterEqual(p['max_extension'],2)
        self.assertLessEqual(p['max_extension'],cad.MAX_EXTENSION)

    def test_oblique_frame_roundtrip(self):
        for side in (-1,1):
            t=cad.frame(side,45,20)
            self.assertAlmostEqual(np.linalg.det(t[:3,:3]),1.)
            v=self.mask.vertices
            local,f=cad.local_data((v,self.mask.faces),t)
            restored=local@t[:3,:3].T+t[:3,3]
            np.testing.assert_allclose(restored,v,atol=1e-10)

    def test_bridge_moderate_gap_without_thinning(self):
        m=[(-30.,-28.)]
        h=[(-20.,-18.)]
        p=cad.planes(m,h,m,h)
        self.assertIsNotNone(p)
        self.assertAlmostEqual(p['face_gap'],.8,places=5)
        self.assertLessEqual(p['max_extension'],cad.MAX_EXTENSION+1e-9)
        self.assertGreaterEqual(p['mask_face']-cad.DEPTH-m[0][0],cad.FLOOR-1e-9)
        self.assertGreaterEqual(h[0][1]-p['helmet_face']-cad.DEPTH,cad.FLOOR-1e-9)

    def test_missing_wall_rejected(self):
        self.assertIsNone(cad.site(self.ml,self.hl,27,84))

    def test_gap_too_small_rejected(self):
        m=[(-30.,-28.)]
        h=[(-25.,-23.)]
        self.assertIsNone(cad.planes(m,h,m,h))

    def test_gap_too_large_rejected(self):
        m=[(-30.,-28.)]
        h=[(-18.,-16.)]
        self.assertIsNone(cad.planes(m,h,m,h))

    def test_floor_and_bond_rejected_when_curvature_is_excessive(self):
        m=[(-30.,-28.),(-27.,-25.)]
        h=[(-20.,-18.)]
        self.assertIsNone(cad.planes(m,h,m,h))

    def test_straight_removal_preferred(self):
        with patch.object(cad,'pair',return_value={'overlap_points':0}):
            result=cad.geometry_check({'mask':self.mask,'helmet':self.helmet},{})
        self.assertEqual(result['path'],'straight')
        self.assertGreaterEqual(result['samples'],60)

    def test_lift_removal_fallback(self):
        blocker=(np.empty((0,3)),np.empty((0,3),dtype=int))
        def pair(a,b):
            if b is blocker:
                c=a[0].mean(0)
                dy=-29.-c[1]; dz=c[2]-84.
                if .2<=dy<=2.1 and dz<.15:
                    return {'overlap_points':1}
            return {'overlap_points':0}
        with patch.object(cad,'pair',side_effect=pair):
            result=cad.geometry_check({'mask':self.mask,'helmet':self.helmet},{'blocker':blocker})
        self.assertEqual(result['path'],'lift_then_forward')

    def test_blocked_removal_rejected(self):
        blocker=(np.empty((0,3)),np.empty((0,3),dtype=int))
        def pair(a,b):
            return {'overlap_points':int(b is blocker and a[0].mean(0)[1]<-29.2)}
        with patch.object(cad,'pair',side_effect=pair):
            with self.assertRaisesRegex(ValueError,'Removal blocked'):
                cad.geometry_check({'mask':self.mask,'helmet':self.helmet},{'blocker':blocker})

    def test_boolean_seat_roundtrip(self):
        try:
            import manifold3d
        except ImportError:
            self.skipTest('manifold3d unavailable')
        p=cad.site(self.ml,self.hl,22,84)
        self.assertIsNotNone(p)
        for role,original in [('mask',self.mask),('helmet',self.helmet)]:
            result=cad.modify(original,[p],role)
            cad.verify_seats(original,result,[p],role)
            self.assertTrue(result.is_watertight)


if __name__=='__main__':
    unittest.main(verbosity=2)
