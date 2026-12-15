#!/usr/bin/env python3
"""CAD07: body-guided gold extension, top closure and original assembly validation."""
import argparse, hashlib, json, tempfile, shutil
from pathlib import Path
import cadquery as cq
import numpy as np
from build_arm_union_CAD06 import build as previous, build_wrist, loft, outline, cyl, BODY_MOUTH, BODY_NORMAL, BODY_Y, BODY_Z
from cad07_body_reference import body, armor

def ellipse(z,x,y,rx,ry):
    return cq.Workplane('XY',origin=(x,y,z)).ellipse(rx,ry).val()
def oval_loft(rows):
    return cq.Solid.makeLoft([ellipse(*r) for r in rows],ruled=True)
def build(base=None):
    if base is None:base=previous()
    # Lower the shell only; do NOT translate any seat or the whole union.
    skirt=loft([(39.1,outline(-47.7,-38.0,-9.3,9.0)),
                (40.5,outline(-48.5,-36.2,-9.6,9.5)),
                (42.,outline(-48.4,-35.3,-10.0,9.8)),
                (43.2,outline(-48.5,-34.6,-10.5,10.0))])
    skirt=skirt.cut(oval_loft([(38.6,-33,1,9.3,7.5),
                              (40.5,-33,1,9.4,7.6),(43.8,-32.3,1,9.6,7.4)]))
    skirt=skirt.cut(cyl(3.1,3.35,(-44.5,-7.5,38.3),(0,0,1)))
    # Hand clearance: the first unconstrained extension collided with Hand_L.
    skirt=skirt.cut(oval_loft([(38.6,-39.4,3.1,4.9,4.5),
                              (40.8,-39.4,3.1,4.9,4.5),
                              (42.,-39.4,3.1,3.2,3.2),
                              (43.4,-39.4,3.1,2.,2.)]))
    roof=loft([(56.8,outline(-44.6,-34.8,-7.5,7.9)),
               (57.6,outline(-44.7,-33.9,-7.5,7.9)),
               (58.4,outline(-44.3,-33.6,-7.2,7.6))])
    roof=roof.cut(cyl(3.1,3.35,(-37,-3.5,60.9),(0,0,-1)))
    s=base.fuse(skirt,roof).clean()
    if not s.isValid() or len(s.Solids())!=1 or s.Volume()<=0:raise ValueError('Invalid CAD07')
    return s

def polydata(v,f):
    import vtk
    from vtk.util.numpy_support import numpy_to_vtk,numpy_to_vtkIdTypeArray
    p=vtk.vtkPoints();p.SetData(numpy_to_vtk(np.ascontiguousarray(v),deep=True))
    c=vtk.vtkCellArray();c.SetData(numpy_to_vtkIdTypeArray(np.arange(0,3*(len(f)+1),3,dtype=np.int64),deep=True),numpy_to_vtkIdTypeArray(np.asarray(f,dtype=np.int64).ravel(),deep=True))
    m=vtk.vtkPolyData();m.SetPoints(p);m.SetPolys(c);return m

def occupancy(v,f):
    import vtk
    from vtk.util.numpy_support import vtk_to_numpy
    lo=(-65,-17,18);h=.2;sh=(201,176,246)
    im=vtk.vtkImageData();im.SetSpacing(h,h,h);im.SetOrigin(*lo);im.SetDimensions(*sh);im.AllocateScalars(vtk.VTK_UNSIGNED_CHAR,1)
    vtk_to_numpy(im.GetPointData().GetScalars())[:]=1
    st=vtk.vtkPolyDataToImageStencil();st.SetInputData(polydata(v,f));st.SetOutputOrigin(*lo);st.SetOutputSpacing(h,h,h);st.SetOutputWholeExtent(im.GetExtent());st.Update()
    fil=vtk.vtkImageStencil();fil.SetInputData(im);fil.SetStencilConnection(st.GetOutputPort());fil.SetBackgroundValue(0);fil.Update()
    return vtk_to_numpy(fil.GetOutput().GetPointData().GetScalars()).reshape(sh,order='F').astype(bool)

def raycheck(old,new):
    import vtk
    def locator(m):
        l=vtk.vtkStaticCellLocator();l.SetDataSet(polydata(m.vertices,m.faces));l.BuildLocator();return l
    def hit(l,p,d):
        t=vtk.reference(0.);x=[0.,0.,0.];pc=[0.,0.,0.];s=vtk.reference(0);c=vtk.reference(0)
        if not l.IntersectWithLine(p,np.asarray(p)+np.asarray(d)*60,1e-8,t,x,pc,s,c):raise ValueError('Missing magnet ray')
        return np.asarray(x)
    a=locator(old);b=locator(new);stats={}
    for role,o,d,u,v in [('body',BODY_MOUTH,BODY_NORMAL,BODY_Y,BODY_Z),
        ('lower',[-44.5,-7.5,38.7],[0,0,1],[1,0,0],[0,1,0]),
        ('upper',[-37,-3.5,60.5],[0,0,-1],[1,0,0],[0,1,0])]:
        o,d,u,v=map(np.asarray,(o,d,u,v));dep=[];diff=[]
        for r in [0,1,2,2.8]:
            for t in np.linspace(0,2*np.pi,32,endpoint=False):
                q=o+r*(np.cos(t)*u+np.sin(t)*v)
                x=hit(a,q-.05*d,d);y=hit(b,q-.05*d,d)
                dep.append(float(np.dot(y-q,d)));diff.append(float(np.linalg.norm(x-y)))
        if max(diff)>.005 or max(abs(x-2.95) for x in dep)>.005:raise ValueError('Magnetic floor changed: '+role)
        stats[role]={'count':len(dep),'max_difference_mm':max(diff),'min_depth_mm':min(dep),'max_depth_mm':max(dep)}
    return stats

def main(project,out):
    import trimesh
    if out.exists():raise FileExistsError(out)
    refs=body(project/'master');orig=armor(project/'master')
    old=previous();gold=build(old);wrist=build_wrist()
    overlap=gold.intersect(wrist).Volume();gap=gold.distance(wrist)
    if overlap>1e-6 or gap<.19:raise ValueError('CAD pair clearance failed')
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        folder=Path(tmp);assets={};meshes={}
        for name,s in [('Muneca_L_CAD05',wrist),('Union_L_CAD07',gold)]:
            cq.exporters.export(s,str(folder/(name+'.step')))
            p=folder/(name+'.stl');cq.exporters.export(s,str(p),tolerance=.035,angularTolerance=.1)
            m=trimesh.load(str(p),force='mesh')
            if not m.is_watertight or not m.is_winding_consistent or m.volume<=0:raise ValueError('Invalid tessellation '+name)
            meshes[name]=m
            p=folder/(name+'.npz');np.savez_compressed(p,vertices=np.asarray(m.vertices),faces=np.asarray(m.faces))
            assets[name]={'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'vertices':len(m.vertices),'triangles':len(m.faces),'volume_mm3':s.Volume(),'cad_faces':len(s.Faces())}
        p=folder/'baseline.stl';cq.exporters.export(old,str(p),tolerance=.035,angularTolerance=.1)
        ray=raycheck(trimesh.load(str(p),force='mesh'),meshes['Union_L_CAD07']);p.unlink()
        A,B=[occupancy(m.vertices,m.faces) for m in meshes.values()];screen={}
        for name,(v,f) in [('Body_upper',refs['Body_upper']),('Hand_L',refs['Hand_L']),('Original_Hombrera',orig['Original_Hombrera']),('Original_Guante',orig['Original_Guante'])]:
            C=occupancy(v,f);counts=[int((A&C).sum()),int((B&C).sum())]
            screen[name]=counts
            if any(counts):raise ValueError('Sampled assembly overlap: '+name+' '+str(counts))
        info={'revision':'CAD07','wrist_revision':'CAD05','status':'Visual prototype; static grid, no print approval','body_parts_loaded':len(refs),'assets':assets,'exact_pair_intersection_mm3':overlap,'exact_pair_distance_mm':gap,'magnetic_rays':ray,'grid_spacing_mm':.2,'grid_pair_order':['wrist','union'],'grid_overlap_points':screen}
        (folder/'manifest.json').write_text(json.dumps(info,indent=2),encoding='utf-8')
        out.mkdir(exist_ok=False)
        for p in folder.iterdir():shutil.move(str(p),str(out/p.name))
        print(json.dumps(info,indent=2))
if __name__=='__main__':
    project=Path(__file__).resolve().parent.parent
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,default=project/'generated'/'CAD07');main(project,p.parse_args().output)
