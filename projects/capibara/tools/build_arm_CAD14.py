#!/usr/bin/env python3
"""CAD14: reflect the four analytic solids in YZ and screen against actual right body."""
import argparse,hashlib,json,tempfile,shutil
from pathlib import Path
from itertools import combinations
import numpy as np
import cadquery as cq
import trimesh,vtk
from vtk.util.numpy_support import vtk_to_numpy
from build_wrist_CAD08 import build as wrist
from build_arm_union_CAD07 import build as gold,polydata
from build_shoulder_CAD11 import build as shoulder
from build_glove_CAD13 import build as glove
from cad12_armor_panels import refine
from cad07_body_reference import body,npz
from scipy.ndimage import distance_transform_edt

ORIGIN=(20,-20,0);SPACING=.2;DIMS=(226,201,391)
LEFT={'wrist':'Muneca_L_CAD12','gold':'Union_L_CAD12','shoulder':'Hombrera_L_CAD12','glove':'Guante_L_CAD13'}
RIGHT={k:n.replace('_L_','_R_').rsplit('_',1)[0]+'_CAD14' for k,n in LEFT.items()}
def occupancy(v,f):
    im=vtk.vtkImageData();im.SetSpacing(SPACING,SPACING,SPACING);im.SetOrigin(*ORIGIN);im.SetDimensions(*DIMS);im.AllocateScalars(vtk.VTK_UNSIGNED_CHAR,1)
    vtk_to_numpy(im.GetPointData().GetScalars())[:]=1
    st=vtk.vtkPolyDataToImageStencil();st.SetInputData(polydata(v,f));st.SetOutputOrigin(*ORIGIN);st.SetOutputSpacing(SPACING,SPACING,SPACING);st.SetOutputWholeExtent(im.GetExtent());st.Update()
    fil=vtk.vtkImageStencil();fil.SetInputData(im);fil.SetStencilConnection(st.GetOutputPort());fil.SetBackgroundValue(0);fil.Update()
    return vtk_to_numpy(fil.GetOutput().GetPointData().GetScalars()).reshape(DIMS,order='F').astype(bool)

def main(project,out):
    if out.exists():raise FileExistsError(out)
    prev=project/'generated'/'CAD13'
    if not (prev/'manifest.json').exists():raise RuntimeError('Generar CAD13 primero')
    m=json.loads((prev/'manifest.json').read_text(encoding='utf-8'))
    if any(m.get(k)!=v for k,v in {'revision':'CAD13','wrist_revision':'CAD12','union_revision':'CAD12','shoulder_revision':'CAD12','glove_revision':'CAD13'}.items()):raise ValueError('Wrong left assembly')
    refs=body(project/'master')
    for k,n in LEFT.items():npz((prev if k=='glove' else project/'generated'/'CAD12')/(n+'.npz'),m['assets'][n]['sha256'])
    L={'wrist':refine('wrist',wrist()),'gold':refine('gold',gold()),'shoulder':refine('shoulder',shoulder()),'glove':glove()}
    R={k:s.mirror('YZ') for k,s in L.items()}
    pairs={}
    for (k,a),(l,b) in combinations(R.items(),2):
        o=a.intersect(b).Volume();d=a.distance(b)
        if o>1e-6 or abs(d-L[k].distance(L[l]))>.005:raise ValueError('Pair clearance: '+k+'/'+l)
        pairs[k+'/'+l]={'intersection_mm3':o,'distance_mm':d}
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        folder=Path(tmp);assets={n:m['assets'][n] for n in LEFT.values()};meshes={}
        for k,s in R.items():
            n=RIGHT[k];dv=abs(s.Volume()-L[k].Volume())
            if not s.isValid() or len(s.Solids())!=1 or s.Volume()<=0 or dv>1e-5:raise ValueError('Invalid reflected solid '+k)
            cq.exporters.export(s,str(folder/(n+'.step')))
            p=folder/(n+'.stl');cq.exporters.export(s,str(p),tolerance=.035,angularTolerance=.1)
            mesh=trimesh.load(str(p),force='mesh')
            if not mesh.is_watertight or not mesh.is_winding_consistent or mesh.volume<=0:raise ValueError('Invalid STL '+k)
            if np.any(mesh.bounds[0]<np.asarray(ORIGIN)) or np.any(mesh.bounds[1]>np.asarray(ORIGIN)+SPACING*(np.asarray(DIMS)-1)):raise ValueError('Grid does not cover '+k)
            meshes[k]=mesh;p=folder/(n+'.npz');np.savez_compressed(p,vertices=mesh.vertices,faces=mesh.faces)
            assets[n]={'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'vertices':len(mesh.vertices),'triangles':len(mesh.faces),'volume_mm3':s.Volume(),'cad_faces':len(s.Faces()),'mirror_volume_difference_mm3':dv}
        A={k:occupancy(q.vertices,q.faces) for k,q in meshes.items()};screen={};support=None
        for n,(v,f) in refs.items():
            if not any(np.all(v.max(0)>=q.bounds[0]) and np.all(v.min(0)<=q.bounds[1]) for q in meshes.values()):
                screen[n]={'method':'disjoint bounds'};continue
            B=occupancy(v,f);counts={k:int((a&B).sum()) for k,a in A.items()};screen[n]=counts
            if any(counts.values()):raise ValueError('Sampled body overlap '+n)
            if n=='Body_upper':
                D=distance_transform_edt(~B)*SPACING
                support={'minimum_sample_distance_mm':float(D[A['shoulder']].min()),'points_within_1mm':int((A['shoulder']&(D<1)).sum())}
        if support is None or support['points_within_1mm']==0:raise ValueError('Missing right support')
        for k,l in combinations(A,2):
            if (A[k]&A[l]).any():raise ValueError('Sampled pair overlap '+k+'/'+l)
        info={'revision':'CAD14','left_revision':'CAD13','right_revision':'CAD14','status':'Bilateral visual candidate; no print approval','assets':assets,'left_assets':LEFT,'right_assets':RIGHT,'pair_checks':pairs,'grid_origin_mm':ORIGIN,'grid_spacing_mm':SPACING,'grid_dimensions':DIMS,'sampled_body_overlaps':screen,'support_grid':support}
        (folder/'manifest.json').write_text(json.dumps(info,indent=2),encoding='utf-8')
        out.mkdir(exist_ok=False)
        for p in folder.iterdir():shutil.move(str(p),str(out/p.name))
        print(json.dumps(info,indent=2))
if __name__=='__main__':
    project=Path(__file__).resolve().parent.parent
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,default=project/'generated'/'CAD14');main(project,p.parse_args().output)
