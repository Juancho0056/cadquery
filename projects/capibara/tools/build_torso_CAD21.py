#!/usr/bin/env python3
"""CAD21 original-guided back; preserves CAD19 chest and all CAD14 arm assets."""
import argparse,hashlib,json,tempfile,shutil
from pathlib import Path
import numpy as np
import cadquery as cq
import trimesh,vtk
from vtk.util.numpy_support import vtk_to_numpy
from build_back_CAD21 import build,SEATS,ROWS,HINGE_REFERENCE
from build_arm_union_CAD07 import polydata
from cad21_back_colors import face_colors
from cad07_body_reference import body,npz
ORIGIN=(-38,18,26);SPACING=.25;DIMS=(305,113,217)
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
                q=p+2.05*d+r*(np.cos(t)*u+np.sin(t)*w);x=[0.,0.,0.];pc=[0.,0.,0.];tt=vtk.reference(0.);sub=vtk.reference(0);c=vtk.reference(0)
                if not l.IntersectWithLine(q-.05*d,q+20*d,1e-8,tt,x,pc,sub,c):raise ValueError('Missing back seat ray')
                (vals if r<3.1 else rim).append(float((np.array(x)-q)@d))
        if max(abs(x-2.95) for x in vals)>.005 or max(map(abs,rim))>.005:raise ValueError('Back seat failed')
        stats.append({'floor_rays':len(vals),'rim_rays':len(rim),'min_depth_mm':min(vals),'max_depth_mm':max(vals),'max_rim_error_mm':max(map(abs,rim))})
    return stats

def ventcheck(m):
    from build_back_CAD21 import RIGHT,CENTER,mirror,fitted_plane
    l=vtk.vtkStaticCellLocator();l.SetDataSet(polydata(m.vertices,m.faces));l.BuildLocator()
    planes={n:fitted_plane(p,h) for n,p,h in CENTER+RIGHT+[(n+'_L',mirror(p),h) for n,p,h in RIGHT]}
    samples=[('spine',0,z-.575,.85) for z in [54.3,51.2,48.1,45.0]]
    samples += [(n,sign*19,z-.3,.75) for n,sign in [('flank',1),('flank_L',-1)] for z in [42.5,40.0]]
    out=[]
    for n,x,z,target in samples:
        y=float(planes[n]@[x,z,1]);p=[0.,0.,0.];t=vtk.reference(0.);pc=[0.,0.,0.];s=vtk.reference(0);c=vtk.reference(0)
        if not l.IntersectWithLine((x,y+8,z),(x,y-8,z),1e-8,t,p,pc,s,c):raise ValueError('Missing CAD21 vent '+n)
        depth=y-p[1]
        if abs(depth-target)>.01:raise ValueError('CAD21 vent depth '+n)
        out.append({'zone':n,'x_mm':x,'z_mm':z,'depth_mm':depth,'target_mm':target})
    return out

def main(project,out):
    if out.exists():raise FileExistsError(out)
    prior=project/'generated'/'CAD19'
    prev=json.loads((prior/'manifest.json').read_text(encoding='utf-8'))
    if prev.get('revision')!='CAD19' or prev.get('chest_revision')!='CAD19':raise ValueError('Wrong CAD19 source')
    refs=body(project/'master')
    for k,n in prev['left_assets'].items():
        refs[n]=npz(project/'generated'/('CAD13' if k=='glove' else 'CAD12')/(n+'.npz'),prev['assets'][n]['sha256'])
    for n in prev['right_assets'].values():refs[n]=npz(project/'generated'/'CAD14'/(n+'.npz'),prev['assets'][n]['sha256'])
    chest=prev['chest_asset'];refs[chest]=npz(prior/(chest+'.npz'),prev['assets'][chest]['sha256'])
    refs['Original_Correa']=npz(project/'master'/'Correa_ensamblaje.npz','caebca602420338e059db84f6de57dc700243b0143c74c24f9fa957e8ab67e35')
    s,_gold=build();out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        folder=Path(tmp);name='Espaldar_CAD21'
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
        rays=raycheck(m);vents=ventcheck(m);p=folder/(name+'.npz');np.savez_compressed(p,vertices=m.vertices,faces=m.faces,materials=face_colors(m.vertices,m.faces))
        assets=dict(prev['assets']);assets[name]={'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'vertices':len(m.vertices),'triangles':len(m.faces),'cad_faces':len(s.Faces()),'volume_mm3':s.Volume()}
        info={'revision':'CAD21','left_revision':'CAD13','right_revision':'CAD14','chest_revision':'CAD19','back_revision':'CAD21','status':'Independent planar dorsal plates; real recessed vents; visual candidate; no print approval','assets':assets,'left_assets':prev['left_assets'],'right_assets':prev['right_assets'],'chest_asset':chest,'back_asset':name,'hinge_reference_mm':HINGE_REFERENCE,'magnetic_rays':rays,'vent_depths':vents,'grid_spacing_mm':SPACING,'grid_origin_mm':ORIGIN,'grid_dimensions':DIMS,'sampled_overlaps':screen}
        (folder/'manifest.json').write_text(json.dumps(info,indent=2),encoding='utf-8')
        out.mkdir(exist_ok=False)
        for p in folder.iterdir():shutil.move(str(p),str(out/p.name))
        print(json.dumps(info,indent=2))
if __name__=='__main__':
    project=Path(__file__).resolve().parent.parent
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,default=project/'generated'/'CAD21');main(project,p.parse_args().output)
