#!/usr/bin/env python3
"""CAD13: new glove, immutable CAD12 assembly assets."""
import argparse,hashlib,json,tempfile,shutil
from pathlib import Path
import cadquery as cq
import numpy as np
import trimesh,vtk
from vtk.util.numpy_support import vtk_to_numpy
from build_glove_CAD13 import build,P
from build_arm_CAD12 import polydata,hit
from build_wrist_CAD08 import build as build_wrist
from cad12_armor_panels import refine
from cad07_body_reference import body,armor,npz
NAMES=('Muneca_L_CAD12','Union_L_CAD12','Hombrera_L_CAD12')
ORIGIN=(-65,-20,0);SPACING=.2;DIMS=(226,201,391)
def occupancy(v,f):
    im=vtk.vtkImageData();im.SetSpacing(SPACING,SPACING,SPACING);im.SetOrigin(*ORIGIN);im.SetDimensions(*DIMS);im.AllocateScalars(vtk.VTK_UNSIGNED_CHAR,1)
    vtk_to_numpy(im.GetPointData().GetScalars())[:]=1
    st=vtk.vtkPolyDataToImageStencil();st.SetInputData(polydata(v,f));st.SetOutputOrigin(*ORIGIN);st.SetOutputSpacing(SPACING,SPACING,SPACING);st.SetOutputWholeExtent(im.GetExtent());st.Update()
    fil=vtk.vtkImageStencil();fil.SetInputData(im);fil.SetStencilConnection(st.GetOutputPort());fil.SetBackgroundValue(0);fil.Update()
    return vtk_to_numpy(fil.GetOutput().GetPointData().GetScalars()).reshape(DIMS,order='F').astype(bool)
def rays(m,original):
    def loc(v,f):
        l=vtk.vtkStaticCellLocator();l.SetDataSet(polydata(v,f));l.BuildLocator();return l
    a=loc(m.vertices,m.faces);b=loc(*original)
    n=np.array([P['slope'],0,1]);n/=np.linalg.norm(n);u=np.array([1.,0,-P['slope']]);u/=np.linalg.norm(u);w=np.array([0.,1,0])
    p=np.asarray(P['origin'])+P['mouth_offset']*n;depth=[];diff=[];rim=[]
    for r in (0,1,2,2.8,3.55):
        for t in np.linspace(0,2*np.pi,32,endpoint=False):
            q=p+r*(np.cos(t)*u+np.sin(t)*w)
            x=hit(a,q+2*n,-n);y=hit(b,q+2*n,-n)
            if r<3:depth.append(float((q-x)@n));diff.append(float(np.linalg.norm(x-y)))
            else:rim.append(float((q-x)@n))
    if max(abs(x-P['bore_depth']) for x in depth)>.005 or max(map(abs,rim))>.005 or max(diff)>.1:raise ValueError('Glove magnetic seat gate')
    return {'floor_samples':len(depth),'rim_samples':len(rim),'min_depth_mm':min(depth),'max_depth_mm':max(depth),'max_original_floor_difference_mm':max(diff),'max_rim_deviation_mm':max(map(abs,rim))}
def main(project,out):
    if out.exists():raise FileExistsError(out)
    prior=project/'generated'/'CAD12'
    if not (prior/'manifest.json').exists():raise RuntimeError('Generar CAD12 primero: py projects/capibara/tools/build_arm_CAD12.py')
    prev=json.loads((prior/'manifest.json').read_text(encoding='utf-8'))
    if any(prev.get(k)!='CAD12' for k in ('revision','wrist_revision','union_revision','shoulder_revision')):raise ValueError('Wrong CAD12 source')
    refs=body(project/'master');orig=armor(project/'master')
    existing={n:npz(prior/(n+'.npz'),prev['assets'][n]['sha256']) for n in NAMES}
    s=build();wrist=refine('wrist',build_wrist())
    overlap=s.intersect(wrist).Volume();dist=s.distance(wrist)
    if overlap>1e-6 or dist<.19:raise ValueError('Glove/wrist exact CAD clearance gate')
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        folder=Path(tmp);name='Guante_L_CAD13'
        cq.exporters.export(s,str(folder/(name+'.step')))
        stl=folder/(name+'.stl');cq.exporters.export(s,str(stl),tolerance=.035,angularTolerance=.1)
        m=trimesh.load(str(stl),force='mesh')
        if not m.is_watertight or not m.is_winding_consistent or m.volume<=0:raise ValueError('Invalid glove STL')
        p=folder/(name+'.npz');np.savez_compressed(p,vertices=m.vertices,faces=m.faces)
        A=occupancy(m.vertices,m.faces);screen={}
        for label,(v,f) in {**existing,**refs}.items():
            if np.any(v.max(0)<m.bounds[0]) or np.any(v.min(0)>m.bounds[1]):
                screen[label]={'method':'disjoint bounds','overlap_points':0};continue
            count=int((A&occupancy(v,f)).sum());screen[label]={'method':'sampled occupancy','overlap_points':count}
            if count:raise ValueError('Glove overlap: '+label)
        check=rays(m,orig['Original_Guante'])
        assets={n:prev['assets'][n] for n in NAMES}
        assets[name]={'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'vertices':len(m.vertices),'triangles':len(m.faces),'cad_faces':len(s.Faces()),'volume_mm3':s.Volume()}
        info={'revision':'CAD13','wrist_revision':'CAD12','union_revision':'CAD12','shoulder_revision':'CAD12','glove_revision':'CAD13','status':'Visual only; no print approval','parameters':P,'assets':assets,'reference_assets_directory':'CAD12','magnetic_rays':check,'exact_wrist_pair':{'intersection_mm3':overlap,'distance_mm':dist},'grid_origin_mm':ORIGIN,'grid_spacing_mm':SPACING,'grid_dimensions':DIMS,'sampled_overlaps':screen}
        (folder/'manifest.json').write_text(json.dumps(info,indent=2),encoding='utf-8')
        out.mkdir(exist_ok=False)
        for p in folder.iterdir():shutil.move(str(p),str(out/p.name))
        print(json.dumps(info,indent=2))
if __name__=='__main__':
    project=Path(__file__).resolve().parent.parent
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,default=project/'generated'/'CAD13');main(project,p.parse_args().output)
