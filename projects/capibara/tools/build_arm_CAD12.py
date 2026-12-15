#!/usr/bin/env python3
"""CAD12: independent cosmetic variant of CAD08/CAD07/CAD11; full nominal assembly checks."""
import argparse,hashlib,json,tempfile,shutil
from pathlib import Path
from itertools import combinations
import numpy as np
import cadquery as cq
import trimesh,vtk
from vtk.util.numpy_support import vtk_to_numpy
from build_wrist_CAD08 import build as build_wrist
from build_arm_union_CAD07 import build as build_gold,polydata
from build_arm_union_CAD06 import BODY_MOUTH,BODY_NORMAL
from build_shoulder_CAD11 import build as build_shoulder,seats
from cad07_body_reference import body,armor
from cad12_armor_panels import refine,PROFILES

ORIGIN=(-65,-20,18);SPACING=.2;DIMS=(226,201,301)
NAMES={'wrist':'Muneca_L_CAD12','gold':'Union_L_CAD12','shoulder':'Hombrera_L_CAD12'}
def occupancy(v,f):
    im=vtk.vtkImageData();im.SetSpacing(SPACING,SPACING,SPACING);im.SetOrigin(*ORIGIN);im.SetDimensions(*DIMS);im.AllocateScalars(vtk.VTK_UNSIGNED_CHAR,1)
    vtk_to_numpy(im.GetPointData().GetScalars())[:]=1
    st=vtk.vtkPolyDataToImageStencil();st.SetInputData(polydata(v,f));st.SetOutputOrigin(*ORIGIN);st.SetOutputSpacing(SPACING,SPACING,SPACING);st.SetOutputWholeExtent(im.GetExtent());st.Update()
    fil=vtk.vtkImageStencil();fil.SetInputData(im);fil.SetStencilConnection(st.GetOutputPort());fil.SetBackgroundValue(0);fil.Update()
    return vtk_to_numpy(fil.GetOutput().GetPointData().GetScalars()).reshape(DIMS,order='F').astype(bool)
def locator(m):
    l=vtk.vtkStaticCellLocator();l.SetDataSet(polydata(m.vertices,m.faces));l.BuildLocator();return l
def hit(l,q,d):
    t=vtk.reference(0.);x=[0.,0.,0.];pc=[0.,0.,0.];sub=vtk.reference(0);c=vtk.reference(0)
    if not l.IntersectWithLine(q,np.asarray(q)+np.asarray(d)*60,1e-8,t,x,pc,sub,c):raise ValueError('Missing reference ray')
    return np.array(x)
def raycheck(name,old,new):
    definitions={
        'wrist':[('lateral',[-58.45,-.5,35.5],[-1,0,0]),('superior',[-44.5,-7.5,38.5],[0,0,1]),('base',[-49,0,25.15],[-.175,0,-1])],
        'gold':[('body',BODY_MOUTH,-BODY_NORMAL),('lower',[-44.5,-7.5,38.7],[0,0,-1]),('upper',[-37,-3.5,60.5],[0,0,1])],
        'shoulder':[(n,p,d) for n,p,d,r,h in seats()]}
    a,b=locator(old),locator(new);report={}
    for role,p,d in definitions[name]:
        p=np.asarray(p);d=np.asarray(d,dtype=float);d/=np.linalg.norm(d)
        u=np.cross(d,[0,1,0] if abs(d[1])<.9 else [1,0,0]);u/=np.linalg.norm(u);v=np.cross(d,u);diff=[]
        for r in (0,1,2,2.8,3.55):
            for t in np.linspace(0,2*np.pi,32,endpoint=False):
                q=p+r*(np.cos(t)*u+np.sin(t)*v)+.1*d
                diff.append(float(np.linalg.norm(hit(a,q,-d)-hit(b,q,-d))))
        if max(diff)>.005:raise ValueError('Reference changed: '+name+' '+role)
        report[role]={'samples':len(diff),'max_difference_mm':max(diff)}
    return report
def main(project,out):
    if out.exists():raise FileExistsError(out)
    refs=body(project/'master');orig=armor(project/'master')
    old={'wrist':build_wrist(),'gold':build_gold(),'shoulder':build_shoulder()}
    new={n:refine(n,s) for n,s in old.items()}
    pairs={}
    for (n,a),(k,b) in combinations(new.items(),2):
        overlap=a.intersect(b).Volume();dist=a.distance(b);baseline=old[n].distance(old[k])
        if overlap>1e-6 or dist<baseline-.005:raise ValueError('CAD pair clearance changed '+n+'/'+k)
        pairs[n+'/'+k]={'overlap_mm3':overlap,'distance_mm':dist,'baseline_distance_mm':baseline}
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        folder=Path(tmp);assets={};meshes={};checks={}
        for n,s in new.items():
            name=NAMES[n];cq.exporters.export(s,str(folder/(name+'.step')))
            path=folder/(name+'.stl');cq.exporters.export(s,str(path),tolerance=.035,angularTolerance=.1)
            m=trimesh.load(str(path),force='mesh')
            if not m.is_watertight or not m.is_winding_consistent or m.volume<=0:raise ValueError('Invalid STL '+name)
            baseline=folder/'baseline.stl';cq.exporters.export(old[n],str(baseline),tolerance=.035,angularTolerance=.1)
            checks[n]=raycheck(n,trimesh.load(str(baseline),force='mesh'),m);baseline.unlink()
            meshes[n]=m;path=folder/(name+'.npz');np.savez_compressed(path,vertices=m.vertices,faces=m.faces)
            assets[name]={'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'vertices':len(m.vertices),'triangles':len(m.faces),'cad_faces':len(s.Faces()),'volume_mm3':s.Volume(),'added_volume_mm3':s.Volume()-old[n].Volume()}
        A={n:occupancy(m.vertices,m.faces) for n,m in meshes.items()};screen={}
        for name,(v,f) in {'Body_upper':refs['Body_upper'],'Hand_L':refs['Hand_L'],'Original_Guante':orig['Original_Guante']}.items():
            B=occupancy(v,f);screen[name]={n:int((a&B).sum()) for n,a in A.items()}
            if any(screen[name].values()):raise ValueError('Sampled overlap: '+name)
        info={'revision':'CAD12','wrist_revision':'CAD12','union_revision':'CAD12','shoulder_revision':'CAD12','baseline':{'wrist':'CAD08','union':'CAD07','shoulder':'CAD11'},'status':'Cosmetic candidate; side seats still experimental; no print approval','profiles':PROFILES,'assets':assets,'pair_checks':pairs,'reference_rays':checks,'grid_spacing_mm':SPACING,'grid_origin_mm':ORIGIN,'grid_dimensions':DIMS,'sampled_overlaps':screen}
        (folder/'manifest.json').write_text(json.dumps(info,indent=2),encoding='utf-8')
        out.mkdir(exist_ok=False)
        for p in folder.iterdir():shutil.move(str(p),str(out/p.name))
        print(json.dumps(info,indent=2))
if __name__=='__main__':
    project=Path(__file__).resolve().parent.parent
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,default=project/'generated'/'CAD12');main(project,p.parse_args().output)
