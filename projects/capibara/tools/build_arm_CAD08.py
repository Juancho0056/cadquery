#!/usr/bin/env python3
"""CAD08: extend side wall taper on the wrist; gold CAD07 unchanged."""
import argparse, hashlib, json, tempfile, shutil
from pathlib import Path
import cadquery as cq
import numpy as np
from build_arm_union_CAD07 import build as build_gold, previous, occupancy, polydata, raycheck
from build_wrist_CAD05 import build as build_previous_wrist
from build_wrist_CAD08 import build as build_wrist
from cad07_body_reference import body, armor

def wrist_raycheck(old,new):
    import vtk
    def locator(m):
        l=vtk.vtkStaticCellLocator();l.SetDataSet(polydata(m.vertices,m.faces));l.BuildLocator();return l
    def hit(l,p,d):
        t=vtk.reference(0.);x=[0.,0.,0.];pc=[0.,0.,0.];sub=vtk.reference(0);cell=vtk.reference(0)
        if not l.IntersectWithLine(p,np.asarray(p)+np.asarray(d)*60,1e-8,t,x,pc,sub,cell):raise ValueError('Missing wrist ray')
        return np.asarray(x)
    a,b=locator(old),locator(new);stats={}
    for role in ('lateral','superior','base','key'):
        diff=[]
        for r in (0,1,2,2.8):
            for t in np.linspace(0,2*np.pi,32,endpoint=False):
                u,v=r*np.cos(t),r*np.sin(t)
                if role=='lateral':p,d=(-65,-.5+u,35.5+v),(1,0,0)
                elif role=='superior':p,d=(-44.5+u,-7.5+v,60),(0,0,-1)
                elif role=='base':p,d=(-49+u,v,18),(0,0,1)
                else:p,d=(-43.5+u*.25,v*.5,18),(0,0,1)
                diff.append(float(np.linalg.norm(hit(a,p,d)-hit(b,p,d))))
        if max(diff)>.005:raise ValueError('Wrist reference changed: '+role)
        stats[role]={'count':len(diff),'max_difference_mm':max(diff)}
    return stats

def main(project,out):
    import trimesh
    if out.exists():raise FileExistsError(out)
    refs=body(project/'master');orig=armor(project/'master')
    old=previous();gold=build_gold(old);wrist=build_wrist()
    overlap=gold.intersect(wrist).Volume();gap=gold.distance(wrist)
    if overlap>1e-6 or gap<.19:raise ValueError('CAD pair clearance failed')
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        folder=Path(tmp);assets={};meshes={}
        for name,s in [('Muneca_L_CAD08',wrist),('Union_L_CAD07',gold)]:
            cq.exporters.export(s,str(folder/(name+'.step')))
            p=folder/(name+'.stl');cq.exporters.export(s,str(p),tolerance=.035,angularTolerance=.1)
            m=trimesh.load(str(p),force='mesh')
            if not m.is_watertight or not m.is_winding_consistent or m.volume<=0:raise ValueError('Invalid tessellation '+name)
            meshes[name]=m
            p=folder/(name+'.npz');np.savez_compressed(p,vertices=np.asarray(m.vertices),faces=np.asarray(m.faces))
            assets[name]={'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'vertices':len(m.vertices),'triangles':len(m.faces),'volume_mm3':s.Volume(),'cad_faces':len(s.Faces())}
        p=folder/'baseline.stl';cq.exporters.export(old,str(p),tolerance=.035,angularTolerance=.1)
        ray=raycheck(trimesh.load(str(p),force='mesh'),meshes['Union_L_CAD07']);p.unlink()
        p=folder/'baseline_wrist.stl';cq.exporters.export(build_previous_wrist(),str(p),tolerance=.035,angularTolerance=.1)
        wrist_rays=wrist_raycheck(trimesh.load(str(p),force='mesh'),meshes['Muneca_L_CAD08']);p.unlink()
        A,B=[occupancy(m.vertices,m.faces) for m in meshes.values()];screen={}
        for name,(v,f) in [('Body_upper',refs['Body_upper']),('Hand_L',refs['Hand_L']),('Original_Hombrera',orig['Original_Hombrera']),('Original_Guante',orig['Original_Guante'])]:
            C=occupancy(v,f);counts=[int((A&C).sum()),int((B&C).sum())]
            screen[name]=counts
            if any(counts):raise ValueError('Sampled assembly overlap: '+name+' '+str(counts))
        info={'revision':'CAD08','wrist_revision':'CAD08','union_revision':'CAD07','status':'Visual prototype; static grid, no print approval','body_parts_loaded':len(refs),'assets':assets,'exact_pair_intersection_mm3':overlap,'exact_pair_distance_mm':gap,'magnetic_rays':ray,'wrist_reference_rays':wrist_rays,'grid_spacing_mm':.2,'grid_pair_order':['wrist','union'],'grid_overlap_points':screen}
        (folder/'manifest.json').write_text(json.dumps(info,indent=2),encoding='utf-8')
        out.mkdir(exist_ok=False)
        for p in folder.iterdir():shutil.move(str(p),str(out/p.name))
        print(json.dumps(info,indent=2))
if __name__=='__main__':
    project=Path(__file__).resolve().parent.parent
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,default=project/'generated'/'CAD08');main(project,p.parse_args().output)
