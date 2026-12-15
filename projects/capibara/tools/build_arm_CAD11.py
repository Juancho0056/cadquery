#!/usr/bin/env python3
"""Generate CAD11 shoulder and reuse immutable verified CAD08 wrist/CAD07 gold."""
import argparse,hashlib,json,tempfile,shutil
from pathlib import Path
import numpy as np
import cadquery as cq
import trimesh,vtk
from vtk.util.numpy_support import vtk_to_numpy
from build_shoulder_CAD11 import build,seats,P
from build_arm_union_CAD07 import polydata
from cad07_body_reference import body,armor,npz
NAMES=('Muneca_L_CAD08','Union_L_CAD07')
ORIGIN=(-65,-20,48);SPACING=.2;DIMS=(226,201,161)
def occupancy(v,f):
    im=vtk.vtkImageData();im.SetSpacing(SPACING,SPACING,SPACING);im.SetOrigin(*ORIGIN);im.SetDimensions(*DIMS);im.AllocateScalars(vtk.VTK_UNSIGNED_CHAR,1)
    vtk_to_numpy(im.GetPointData().GetScalars())[:]=1
    st=vtk.vtkPolyDataToImageStencil();st.SetInputData(polydata(v,f));st.SetOutputOrigin(*ORIGIN);st.SetOutputSpacing(SPACING,SPACING,SPACING);st.SetOutputWholeExtent(im.GetExtent());st.Update()
    fil=vtk.vtkImageStencil();fil.SetInputData(im);fil.SetStencilConnection(st.GetOutputPort());fil.SetBackgroundValue(0);fil.Update()
    return vtk_to_numpy(fil.GetOutput().GetPointData().GetScalars()).reshape(DIMS,order='F').astype(bool)
def rays(v,f):
    l=vtk.vtkStaticCellLocator();l.SetDataSet(polydata(v,f));l.BuildLocator()
    def hit(q,d):
        t=vtk.reference(0.);x=[0.,0.,0.];pc=[0.,0.,0.];sub=vtk.reference(0);c=vtk.reference(0)
        if not l.IntersectWithLine(q,np.asarray(q)+np.asarray(d)*60,1e-8,t,x,pc,sub,c):raise ValueError('Missing shoulder ray')
        return np.array(x)
    report={}
    for name,p,d,r,h in seats():
        p=np.asarray(p);d=np.asarray(d);u=np.cross(d,[1,0,0]);u=u/np.linalg.norm(u);v=np.cross(d,u)
        dep=[];rim=[]
        for rad in [0,1,2,2.8]:
            for theta in np.linspace(0,2*np.pi,32,endpoint=False):
                q=p+rad*(np.cos(theta)*u+np.sin(theta)*v)
                dep.append(float(np.dot(q-hit(q+.05*d,-d),d)))
        for theta in np.linspace(0,2*np.pi,32,endpoint=False):
            q=p+3.55*(np.cos(theta)*u+np.sin(theta)*v)
            rim.append(float(np.dot(q-hit(q+.05*d,-d),d)))
        if max(abs(a-2.95) for a in dep)>.005 or max(abs(a) for a in rim)>.005:raise ValueError('Shoulder seat gate: '+name)
        report[name]={'floor_samples':len(dep),'rim_samples':len(rim),'min_depth_mm':min(dep),'max_depth_mm':max(dep),'max_rim_deviation_mm':max(map(abs,rim))}
    return report
def main(project,out):
    if out.exists():raise FileExistsError(out)
    prior=project/'generated'/'CAD08'
    if not (prior/'manifest.json').exists():raise RuntimeError('Generar CAD08 primero: py projects/capibara/tools/build_arm_CAD08.py')
    prev=json.loads((prior/'manifest.json').read_text(encoding='utf-8'))
    if prev.get('revision')!='CAD08' or prev.get('wrist_revision')!='CAD08' or prev.get('union_revision')!='CAD07':raise ValueError('Wrong CAD08 source')
    ref=body(project/'master');orig=armor(project/'master')
    existing={n:npz(prior/(n+'.npz'),prev['assets'][n]['sha256']) for n in NAMES}
    s=build();out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        folder=Path(tmp);name='Hombrera_L_CAD11'
        cq.exporters.export(s,str(folder/(name+'.step')))
        stl=folder/(name+'.stl');cq.exporters.export(s,str(stl),tolerance=.035,angularTolerance=.1)
        m=trimesh.load(str(stl),force='mesh')
        if not m.is_watertight or not m.is_winding_consistent or m.volume<=0:raise ValueError('Invalid shoulder tessellation')
        p=folder/(name+'.npz');np.savez_compressed(p,vertices=m.vertices,faces=m.faces)
        A=occupancy(m.vertices,m.faces);screen={}
        for label,(v,f) in {**existing,'Body_upper':ref['Body_upper'],'Hand_L':ref['Hand_L'],'Original_Guante':orig['Original_Guante']}.items():
            if np.any(v.max(0)<m.bounds[0]) or np.any(v.min(0)>m.bounds[1]):screen[label]=0;continue
            screen[label]=int((A&occupancy(v,f)).sum())
            if screen[label]:raise ValueError('Static sampled shoulder overlap: '+label)
        check=rays(m.vertices,m.faces)
        # Distance between occupied grid samples, not exact surface clearance.
        from scipy.ndimage import distance_transform_edt
        B=occupancy(*ref['Body_upper'])
        D=distance_transform_edt(~B)*SPACING
        body_distance=float(D[A].min())
        near_count=int((A&(D<1.)).sum())
        if body_distance<.4 or body_distance>1.0 or near_count<2500:
            raise ValueError('Shoulder support clearance outside sampled design window')
        support={'minimum_sample_distance_mm':body_distance,'occupied_points_within_1mm':near_count}
        assets={n:prev['assets'][n] for n in NAMES}
        assets[name]={'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'vertices':len(m.vertices),'triangles':len(m.faces),'cad_faces':len(s.Faces()),'volume_mm3':s.Volume()}
        info={'revision':'CAD11','wrist_revision':'CAD08','union_revision':'CAD07','shoulder_revision':'CAD11','status':'Visual only; extended body-facing support; experimental side seats','parameters':P,'assets':assets,'reference_assets_directory':'CAD08','magnetic_rays':check,'grid_origin_mm':ORIGIN,'grid_spacing_mm':SPACING,'grid_dimensions':DIMS,'sampled_overlaps':screen,'support_grid':support}
        (folder/'manifest.json').write_text(json.dumps(info,indent=2),encoding='utf-8')
        out.mkdir(exist_ok=False)
        for p in folder.iterdir():shutil.move(str(p),str(out/p.name))
        print(json.dumps(info,indent=2))
if __name__=='__main__':
    project=Path(__file__).resolve().parent.parent
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,default=project/'generated'/'CAD11');main(project,p.parse_args().output)
