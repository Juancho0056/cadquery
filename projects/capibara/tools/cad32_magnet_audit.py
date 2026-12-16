"""Sample axial wall intervals. No magnet cutting or retention approval."""
import numpy as np
import vtk
from build_arm_union_CAD07 import polydata

def locator(data):
    l=vtk.vtkOBBTree();l.SetDataSet(polydata(*data));l.BuildLocator();return l

def hits(l,a,b,axis):
    pts=vtk.vtkPoints();ids=vtk.vtkIdList();l.IntersectWithLine(a,b,pts,ids)
    return [float(pts.GetPoint(i)[axis]) for i in range(pts.GetNumberOfPoints())]

def audit(models):
    h=locator(models['helmet']);m=locator(models['mask'])
    result={'disc_axes':{},'mask_candidate_rays':{},'status':'No magnet holes cut; center-ray measurements alone are not sufficient for a seat'}
    for k,s in [('discL',-1),('discR',1)]:
        v=models[k][0];y,z=(v[:,1:].min(0)+v[:,1:].max(0))/2
        a=[0,y,z];b=[40*s,y,z]
        q=hits(h,a,b,0);p=hits(locator(models[k]),a,b,0)
        if len(q)<2 or len(p)<2:raise ValueError('Missing disc center intervals '+k)
        result['disc_axes'][k]={'yz_mm':[float(y),float(z)],'shell_crossings_x_mm':q,'disc_crossings_x_mm':p,'outer_shell_interval_mm':abs(q[-1]-q[-2]),'gap_mm':abs(p[0]-q[-1]),'disc_interval_mm':abs(p[-1]-p[0])}
    for x in [-24,-22,22,24]:
        for z in [80,88]:
            a=[x,-55,z];b=[x,45,z]
            result['mask_candidate_rays'][f'{x},{z}']={'mask_crossings_y_mm':hits(m,a,b,1),'shell_crossings_y_mm':hits(h,a,b,1)}
    return result
