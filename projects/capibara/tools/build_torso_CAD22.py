#!/usr/bin/env python3
"""CAD22: generate five independent solid assets; preserve CAD14 arms."""
import argparse, hashlib, json, tempfile, shutil
from itertools import combinations
from pathlib import Path
import numpy as np
import cadquery as cq
import trimesh, vtk
from vtk.util.numpy_support import vtk_to_numpy
from build_back_CAD22 import back, fin, MOUNTS, D, DEPTH, RECESS, INSERT, GUIDE, TONGUE
from build_chest_CAD22 import build as chest
from build_torso_CAD19 import raycheck as front_rays, body_clearance as front_clearance
from build_torso_CAD21 import raycheck as back_rays
from build_arm_union_CAD07 import polydata
from cad07_body_reference import body, npz
from cad19_chest_colors import face_colors as chest_colors
from cad21_back_colors import face_colors as back_colors
NAMES={'back':'Espaldar_CAD22','chest':'Pechera_CAD22','L':'Aleta_L_CAD22','C':'Aleta_C_CAD22','R':'Aleta_R_CAD22'}
SPACING=.25

def grid(v,f,lo,shape):
    im=vtk.vtkImageData();im.SetSpacing(*([SPACING]*3));im.SetOrigin(*lo);im.SetDimensions(*shape);im.AllocateScalars(vtk.VTK_UNSIGNED_CHAR,1)
    vtk_to_numpy(im.GetPointData().GetScalars())[:]=1
    st=vtk.vtkPolyDataToImageStencil();st.SetInputData(polydata(v,f));st.SetOutputOrigin(*lo);st.SetOutputSpacing(*([SPACING]*3));st.SetOutputWholeExtent(im.GetExtent());st.Update()
    fl=vtk.vtkImageStencil();fl.SetInputData(im);fl.SetStencilConnection(st.GetOutputPort());fl.SetBackgroundValue(0);fl.Update()
    return vtk_to_numpy(fl.GetOutput().GetPointData().GetScalars()).reshape(shape,order='F').astype(bool)

def probe(m,p,d,depth):
    l=vtk.vtkStaticCellLocator();l.SetDataSet(polydata(m.vertices,m.faces));l.BuildLocator()
    p=np.asarray(p);d=np.asarray(d,dtype=float);u=np.cross(d,[1,0,0]);u/=np.linalg.norm(u);w=np.cross(d,u)
    floors=[];rims=[]
    for r in [0,1,2,2.8,3.6]:
        for t in np.linspace(0,2*np.pi,32,endpoint=False):
            q=p+r*(np.cos(t)*u+np.sin(t)*w);x=[0.,0.,0.];pc=[0.,0.,0.];tt=vtk.reference(0.);sub=vtk.reference(0);c=vtk.reference(0)
            if not l.IntersectWithLine(q-.05*d,q+20*d,1e-8,tt,x,pc,sub,c):raise ValueError('Missing fin magnet ray')
            (floors if r<3.1 else rims).append(float((np.array(x)-q)@d))
    if max(abs(x-depth) for x in floors)>.005 or max(map(abs,rims))>.005:raise ValueError('Fin magnet depth/rim failed')
    return {'floor_samples':len(floors),'rim_samples':len(rims),'min_depth_mm':min(floors),'max_depth_mm':max(floors),'max_rim_error_mm':max(map(abs,rims))}

def main(project,out):
    if out.exists():raise FileExistsError(out)
    prior=project/'generated'/'CAD14';prev=json.loads((prior/'manifest.json').read_text(encoding='utf-8'))
    if prev.get('revision')!='CAD14':raise ValueError('Wrong bilateral source')
    refs=body(project/'master')
    for k,n in prev['left_assets'].items():
        refs[n]=npz(project/'generated'/('CAD13' if k=='glove' else 'CAD12')/(n+'.npz'),prev['assets'][n]['sha256'])
    for n in prev['right_assets'].values():refs[n]=npz(prior/(n+'.npz'),prev['assets'][n]['sha256'])
    refs['Original_Correa']=npz(project/'master'/'Correa_ensamblaje.npz','caebca602420338e059db84f6de57dc700243b0143c74c24f9fa957e8ab67e35')
    solids={'back':back(),'chest':chest(),**{k:fin(k) for k in MOUNTS}}
    pairs={}
    for (k,a),(l,b) in combinations(solids.items(),2):
        overlap=a.intersect(b).Volume();gap=a.distance(b)
        if overlap>1e-6 or gap<.14:raise ValueError('CAD pair interference '+k+'/'+l)
        pairs[k+'/'+l]={'intersection_mm3':overlap,'distance_mm':gap}
    removal={}
    for k in MOUNTS:
        removal[k]={}
        for dy in [1,3,8]:
            v=solids['back'].intersect(solids[k].translate((0,dy,0))).Volume()
            if v>1e-6:raise ValueError('Sampled removal blocked '+k)
            removal[k][str(dy)]=v
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        folder=Path(tmp);assets=dict(prev['assets']);meshes={};screen={}
        for k,s in solids.items():
            n=NAMES[k]
            if not s.isValid() or len(s.Solids())!=1 or s.Volume()<=0:raise ValueError('Invalid CAD '+k)
            cq.exporters.export(s,str(folder/(n+'.step')))
            p=folder/(n+'.stl');cq.exporters.export(s,str(p),tolerance=.035,angularTolerance=.1)
            m=trimesh.load(str(p),force='mesh');meshes[k]=m
            if not m.is_watertight or not m.is_winding_consistent or m.volume<=0:raise ValueError('Invalid STL '+k)
            lo=np.floor((m.bounds[0]-.5)/SPACING)*SPACING;shape=tuple((np.ceil((m.bounds[1]+.5-lo)/SPACING)).astype(int)+1)
            A=grid(m.vertices,m.faces,lo,shape);screen[k]={}
            for label,(v,f) in refs.items():
                if np.any(v.max(0)<m.bounds[0]) or np.any(v.min(0)>m.bounds[1]):
                    screen[k][label]={'method':'disjoint bounds','overlap_points':0};continue
                count=int((A&grid(v,f,lo,shape)).sum());screen[k][label]={'method':'grid','overlap_points':count}
                if count:raise ValueError('Sampled overlap '+k+'/'+label)
            p=folder/(n+'.npz');data={'vertices':m.vertices,'faces':m.faces}
            if k=='chest':data['materials']=chest_colors(m.vertices,m.faces)
            if k=='back':data['materials']=back_colors(m.vertices,m.faces)
            np.savez_compressed(p,**data)
            assets[n]={'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'vertices':len(m.vertices),'triangles':len(m.faces),'volume_mm3':s.Volume(),'cad_faces':len(s.Faces())}
        checks={'chest':front_rays(meshes['chest']),'back':back_rays(meshes['back'])}
        for k,(x,z,y) in MOUNTS.items():
            checks['mount_'+k]=probe(meshes['back'],[x,y-RECESS,z],[0,-1,0],DEPTH)
            checks['fin_'+k]=probe(meshes[k],[x,y-INSERT,z],[0,1,0],DEPTH)
        info={'revision':'CAD22','left_revision':'CAD13','right_revision':'CAD14','chest_revision':'CAD22','back_revision':'CAD22','status':'Visual and fit prototype; not approved for printing','assets':assets,'left_assets':prev['left_assets'],'right_assets':prev['right_assets'],'chest_asset':NAMES['chest'],'back_asset':NAMES['back'],'fin_assets':{k:NAMES[k] for k in MOUNTS},'mounts':MOUNTS,'guide_mm':GUIDE,'tongue_mm':TONGUE,'magnetic_rays':checks,'front_body_clearance':front_clearance(refs['Body_upper']),'pair_checks':pairs,'sampled_removal_offsets_mm':removal,'grid_spacing_mm':SPACING,'sampled_overlaps':screen}
        (folder/'manifest.json').write_text(json.dumps(info,indent=2),encoding='utf-8')
        out.mkdir(exist_ok=False)
        for p in folder.iterdir():shutil.move(str(p),str(out/p.name))
        print(json.dumps(info,indent=2))
if __name__=='__main__':
    project=Path(__file__).resolve().parent.parent
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,default=project/'generated'/'CAD22');main(project,p.parse_args().output)
