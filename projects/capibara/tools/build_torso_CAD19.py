#!/usr/bin/env python3
"""CAD19 reconstructed chest; preserves all eight CAD14 arm assets."""
import argparse,hashlib,json,tempfile,shutil
from pathlib import Path
import numpy as np
import cadquery as cq
import trimesh,vtk
from vtk.util.numpy_support import vtk_to_numpy
from build_chest_CAD19 import build,SEATS,ROWS,MOUTH,DEPTH
from cad19_chest_colors import face_colors
from build_arm_union_CAD07 import polydata
from cad07_body_reference import body,npz
ORIGIN=(-38,-45,20);SPACING=.25;DIMS=(305,145,177)
def occupancy(v,f):
    im=vtk.vtkImageData();im.SetSpacing(SPACING,SPACING,SPACING);im.SetOrigin(*ORIGIN);im.SetDimensions(*DIMS);im.AllocateScalars(vtk.VTK_UNSIGNED_CHAR,1)
    vtk_to_numpy(im.GetPointData().GetScalars())[:]=1
    st=vtk.vtkPolyDataToImageStencil();st.SetInputData(polydata(v,f));st.SetOutputOrigin(*ORIGIN);st.SetOutputSpacing(SPACING,SPACING,SPACING);st.SetOutputWholeExtent(im.GetExtent());st.Update()
    fil=vtk.vtkImageStencil();fil.SetInputData(im);fil.SetStencilConnection(st.GetOutputPort());fil.SetBackgroundValue(0);fil.Update()
    return vtk_to_numpy(fil.GetOutput().GetPointData().GetScalars()).reshape(DIMS,order='F').astype(bool)
def raycheck(m):
    l=vtk.vtkStaticCellLocator();l.SetDataSet(polydata(m.vertices,m.faces));l.BuildLocator()
    stats=[]
    for p,d in SEATS:
        p=np.array(p);d=np.array(d);u=np.cross(d,[1,0,0]);u/=np.linalg.norm(u);w=np.cross(d,u);vals=[];rim=[]
        for r in [0,1,2,2.8,3.6]:
            for t in np.linspace(0,2*np.pi,32,endpoint=False):
                q=p+MOUTH*d+r*(np.cos(t)*u+np.sin(t)*w);x=[0.,0.,0.];pc=[0.,0.,0.];tt=vtk.reference(0.);sub=vtk.reference(0);c=vtk.reference(0)
                if not l.IntersectWithLine(q-.05*d,q+20*d,1e-8,tt,x,pc,sub,c):raise ValueError('Missing chest seat ray')
                (vals if r<3.1 else rim).append(float((np.array(x)-q)@d))
        if max(abs(x-DEPTH) for x in vals)>.005 or max(map(abs,rim))>.005:raise ValueError('Chest seat failed')
        stats.append({'floor_rays':len(vals),'rim_rays':len(rim),'min_depth_mm':min(vals),'max_depth_mm':max(vals),'max_rim_error_mm':max(map(abs,rim))})
    return stats

def body_clearance(body_mesh):
    """Measure outermost body surface along every seat axis, including collar footprint."""
    l=vtk.vtkStaticCellLocator();l.SetDataSet(polydata(*body_mesh));l.BuildLocator()
    stats=[]
    for p,d in SEATS:
        p=np.array(p);d=np.array(d);u=np.cross(d,[1,0,0]);u/=np.linalg.norm(u);w=np.cross(d,u)
        values=[]
        for r in [0,1,2,2.8,3.1,3.5,4,4.6,4.7]:
            for t in np.linspace(0,2*np.pi,64,endpoint=False):
                q=p+r*(np.cos(t)*u+np.sin(t)*w)
                x=[0.,0.,0.];pc=[0.,0.,0.];tt=vtk.reference(0.);sub=vtk.reference(0);c=vtk.reference(0)
                if not l.IntersectWithLine(q+10*d,q-8*d,1e-8,tt,x,pc,sub,c):raise ValueError('Missing body surface ray')
                values.append(float((np.array(x)-q)@d))
        gap=MOUTH-max(values)
        if gap<.20:raise ValueError('Insufficient sampled body clearance')
        stats.append({'samples':len(values),'max_body_projection_mm':max(values),'min_axial_clearance_mm':gap,
                      'nominal_dry_magnet_gap_mm':MOUTH+DEPTH-2.7})
    return stats

def main(project,out):
    if out.exists():raise FileExistsError(out)
    prior=project/'generated'/'CAD14'
    prev=json.loads((prior/'manifest.json').read_text(encoding='utf-8'))
    if prev.get('revision')!='CAD14':raise ValueError('Wrong CAD14 source')
    refs=body(project/'master')
    for k,n in prev['left_assets'].items():
        refs[n]=npz(project/'generated'/('CAD13' if k=='glove' else 'CAD12')/(n+'.npz'),prev['assets'][n]['sha256'])
    for n in prev['right_assets'].values():refs[n]=npz(prior/(n+'.npz'),prev['assets'][n]['sha256'])
    refs['Original_Correa']=npz(project/'master'/'Correa_ensamblaje.npz','caebca602420338e059db84f6de57dc700243b0143c74c24f9fa957e8ab67e35')
    s=build();out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        folder=Path(tmp);name='Pechera_CAD19'
        cq.exporters.export(s,str(folder/(name+'.step')))
        stl=folder/(name+'.stl');cq.exporters.export(s,str(stl),tolerance=.035,angularTolerance=.1)
        m=trimesh.load(str(stl),force='mesh')
        if not m.is_watertight or not m.is_winding_consistent or m.volume<=0:raise ValueError('Invalid tessellation')
        lo=np.asarray(ORIGIN);hi=lo+SPACING*(np.asarray(DIMS)-1)
        if np.any(m.bounds[0]<lo) or np.any(m.bounds[1]>hi):raise ValueError('Incomplete grid')
        A=occupancy(m.vertices,m.faces);screen={}
        for label,(v,f) in refs.items():
            if np.any(v.max(0)<m.bounds[0]) or np.any(v.min(0)>m.bounds[1]):screen[label]={'method':'disjoint bounds','overlap_points':0};continue
            count=int((A&occupancy(v,f)).sum());screen[label]={'method':'grid','overlap_points':count}
            if count:raise ValueError('Sampled overlap: '+label)
        rays=raycheck(m);clearance=body_clearance(refs['Body_upper']);p=folder/(name+'.npz');np.savez_compressed(p,vertices=m.vertices,faces=m.faces,materials=face_colors(m.vertices,m.faces))
        assets=dict(prev['assets']);assets[name]={'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'vertices':len(m.vertices),'triangles':len(m.faces),'cad_faces':len(s.Faces()),'volume_mm3':s.Volume()}
        info={'revision':'CAD19','left_revision':'CAD13','right_revision':'CAD14','chest_revision':'CAD19','status':'Lowered chevrons and nearer magnet mouths; visual candidate','assets':assets,'left_assets':prev['left_assets'],'right_assets':prev['right_assets'],'chest_asset':name,'magnetic_rays':rays,'body_seat_clearance':clearance,'grid_spacing_mm':SPACING,'grid_origin_mm':ORIGIN,'grid_dimensions':DIMS,'sampled_overlaps':screen}
        (folder/'manifest.json').write_text(json.dumps(info,indent=2),encoding='utf-8')
        out.mkdir(exist_ok=False)
        for p in folder.iterdir():shutil.move(str(p),str(out/p.name))
        print(json.dumps(info,indent=2))
if __name__=='__main__':
    project=Path(__file__).resolve().parent.parent
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,default=project/'generated'/'CAD19');main(project,p.parse_args().output)
