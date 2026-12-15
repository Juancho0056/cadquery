"""CAD31: original helmet family, local lower rim cuts, no global scaling."""
import json
import numpy as np
import vtk
from vtk.util.numpy_support import vtk_to_numpy
from cad07_body_reference import npz,checked
from build_arm_union_CAD07 import polydata

POSES={
 'R12C19J1_Poses.json':'bb88b434af4a25492bb71afa86d31be89e79ddb0494255786ab2ef0a94bf5b96',
 'R12C19J5_Poses.json':'c5640bb8d6e371aebd22da0d57285c7c0d2dabe44e0cd7ec93d6638a210b0f8b',
}
SOURCES={
 'helmet':('P01_01','R13_08B_Casco_candidato.npz','a89207efe8934d002807c1e8901f0ab0738a4dfda553b1db6a8c010a10a35577'),
 'mask':('P01_02','R13_08B_Mascara_candidata.npz','2b69941140eeeb207d1e295d151c471498ed08f6d3ff9ff7bd7a22823ed83a8e'),
 'discL':('P01_03','armadura_original/P01_03.npz','aa8c2809a3ca2d42f91518c19049ab1af294448f6268ec77528a5ff8585c5a44'),
 'discR':('P01_04','armadura_original/P01_04.npz','9144567ed3346f2e07cf6c84884922bf4f37a25cb49aba9238bb62207f3ce341'),
}
ORIGINALS={
 'helmet':('P01_01','armadura_original/P01_01.npz','b64c4f6a450b0ec0f651cbefd7ee7a3b1e543072e26a3663243caf1e70c153ac'),
 'mask':('P01_02','armadura_original/P01_02.npz','0e52d185aad9b299b6ccd494f2e99d8ab6c51fca98341de8b6ef9f94ee29e351'),
}
PLANES=[((0,0,50),(-.92,0,1)),((0,0,50),(.92,0,1)),((0,0,56),(0,-.78,1))]
def load_posed(master,sources=SOURCES):
    poses={}
    for name,h in POSES.items():poses.update(json.loads(checked(master/name,h))['poses'])
    out={}
    for name,(ident,path,h) in sources.items():
        v,f=npz(master/path,h);p=poses[ident];R=np.array(p['R']);t=np.array(p['t'])
        if not np.allclose(R.T@R,np.eye(3),atol=1e-8) or not np.isclose(np.linalg.det(R),1,atol=1e-8):raise ValueError('Non-rigid pose '+ident)
        out[name]=(v@R.T+t,f)
    return out
def trim_helmet(v,f):
    planes=vtk.vtkPlaneCollection()
    for origin,normal in PLANES:
        plane=vtk.vtkPlane();plane.SetOrigin(*origin);plane.SetNormal(*normal);planes.AddItem(plane)
    c=vtk.vtkClipClosedSurface();c.SetInputData(polydata(v,f));c.SetClippingPlanes(planes);c.SetTolerance(1e-7);c.GenerateFacesOn();c.Update()
    t=vtk.vtkTriangleFilter();t.SetInputConnection(c.GetOutputPort());t.Update();d=t.GetOutput()
    return vtk_to_numpy(d.GetPoints().GetData()).copy(),vtk_to_numpy(d.GetPolys().GetConnectivityArray()).reshape(-1,3).copy()
def build(master):
    out=load_posed(master);out['helmet']=trim_helmet(*out['helmet']);return out
