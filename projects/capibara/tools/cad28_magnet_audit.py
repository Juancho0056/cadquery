"""CAD28 sampled axial audit, not a manufacturing release."""
import numpy as np
import vtk
from build_arm_union_CAD07 import polydata
CENTERS=((0.,-16.76),(0.,13.75))
def locator(v,f):
    l=vtk.vtkOBBTree();l.SetDataSet(polydata(v,f));l.BuildLocator();return l
def hits(l,a,b):
    pts=vtk.vtkPoints();ids=vtk.vtkIdList();l.IntersectWithLine(a,b,pts,ids)
    return np.array([pts.GetPoint(i) for i in range(pts.GetNumberOfPoints())])
def audit_lower(body,belt,yellow,back):
    b=locator(*body);c=locator(*belt);result=[]
    for x,y in CENTERS:
        thickness=[];cover=[];clearance=[];gaps=[];counts=[]
        for r in (0.,1.,2.,2.8):
            for t in np.linspace(0,2*np.pi,32,endpoint=False):
                xx=x+r*np.cos(t);yy=y+r*np.sin(t)
                p=hits(b,[xx,yy,-5],[xx,yy,28]);q=hits(c,[xx,yy,-5],[xx,yy,28])
                if len(p)<2 or len(q)<2:raise ValueError('Missing underside ray')
                thickness.append(float(q[1,2]-q[0,2]));cover.append(float(p[1,2]-p[0,2]));clearance.append(float(p[0,2]-q[1,2]));gaps.append(float(p[1,2]-q[1,2]));counts.append((len(p),len(q)))
        result.append({'axis_xy_mm':[x,y],'samples':len(thickness),'belt_first_interval_mm':[min(thickness),max(thickness)],'body_cover_first_interval_mm':[min(cover),max(cover)],'sampled_space_between_first_intervals_mm':[min(clearance),max(clearance)],'floor_to_belt_first_top_mm':[min(gaps),max(gaps)],'center_belt_thickness_mm':thickness[0],'center_body_cover_mm':cover[0],'center_floor_to_belt_top_mm':gaps[0],'crossing_counts':sorted(set(counts)),'status':'Do not drill: 2.95mm seat plus residual wall not verified'})
    p=np.array([0.,29.713679044820548,32.26044346034195]);d=np.array([0.,.9860774255081443,-.1662868332226893]);u=np.array([1.,0,0]);w=np.cross(d,u)
    lr=locator(*back);ly=locator(*yellow);bh=0;yh=0
    for r in [0,1,2,2.8,3.1]:
        for t in np.linspace(0,2*np.pi,32,endpoint=False):
            q=p+r*(np.cos(t)*u+np.sin(t)*w)
            bh+=bool(len(hits(lr,q+15*d,q-5*d)));yh+=bool(len(hits(ly,q+15*d,q-5*d)))
    return {'underside':result,'rear':{'samples':160,'back_hit_count':bh,'yellow_hit_count':yh,'status':'Rear axis obstructed by CAD25; original distorted seat remains unapproved'}}
