#!/usr/bin/env python3
"""CAD33: add optional platform and stepped sole seats; preserve CAD32 head and torso."""
import argparse,hashlib,json,tempfile,shutil
from pathlib import Path
import numpy as np
import cadquery as cq
import trimesh
from cad07_body_reference import npz,body
from build_lower_assembly_CAD30 import screen
from build_base_CAD33 import *
from build_boot_CAD33 import build_boot,checked_mesh,locator,hits
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def export_mesh(m,p):
    m.export(p)
    n=trimesh.load(p,force='mesh')
    if not n.is_watertight or not n.is_winding_consistent or len(n.faces)!=len(m.faces):raise ValueError('STL roundtrip failed '+str(p))
def main(project,out):
    if out.exists():raise FileExistsError(out)
    old=project/'generated'/'CAD32';lower=project/'generated'/'CAD30';prev=json.loads((old/'manifest.json').read_text(encoding='utf-8'))
    if (prev.get('revision'),prev.get('head_revision'),prev.get('boot_revision'))!=('CAD32','CAD32','CAD30'):raise ValueError('Wrong CAD32 baseline')
    assets=dict(prev['assets']);names={s:'Bota_'+s+'_CAD33' for s in CENTERS}
    refs=body(project/'master')
    for k,n in prev['left_assets'].items():refs[n]=npz(project/'generated'/('CAD13' if k=='glove' else 'CAD12')/(n+'.npz'),assets[n]['sha256'])
    for n in prev['right_assets'].values():refs[n]=npz(project/'generated'/'CAD14'/(n+'.npz'),assets[n]['sha256'])
    for n,rev in [(prev['chest_asset'],'CAD22'),(prev['back_asset'],'CAD25'),*[(n,'CAD25') for n in [*prev['fin_assets'].values(),*prev['cap_assets'].values()]],*[(n,'CAD32') for n in prev['head_assets'].values()]]:
        refs[n]=npz(project/'generated'/rev/(n+'.npz'),assets[n]['sha256'])
    for n in [prev['belt_asset'],prev['yellow_asset']]:refs[n]=npz(lower/(n+'.npz'),assets[n]['sha256'])
    models={};reports={};out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        folder=Path(tmp)
        for side,n in names.items():
            oldname=prev['boot_assets'][side];v,f=npz(lower/(oldname+'.npz'),assets[oldname]['sha256'])
            w,g,report=build_boot(v,f,side);m=checked_mesh(w,g)
            models[n]=(w,g);reports[side]=report
            p=folder/(n+'.npz');np.savez_compressed(p,vertices=w,faces=g);export_mesh(m,folder/(n+'.stl'))
            assets[n]={'sha256':digest(p),'vertices':len(w),'triangles':len(g),'volume_mm3':float(m.volume),'source':oldname}
        pn='Plataforma_CAD33';cn='Tapa_iman_CAD33';cover_data=None
        for n,s in [(pn,platform()),(cn,cover())]:
            if not s.isValid() or len(s.Solids())!=1:raise ValueError('Invalid solid '+n)
            cq.exporters.export(s,str(folder/(n+'.step')));cq.exporters.export(s,str(folder/(n+'.stl')),tolerance=.025,angularTolerance=.08)
            m=trimesh.load(folder/(n+'.stl'),force='mesh');checked_mesh(m.vertices,m.faces)
            data={'vertices':m.vertices,'faces':m.faces}
            if n==pn:
                data['materials']=base_colors(m.vertices,m.faces)
                if set(np.unique(data['materials']))!={0,1,2}:raise ValueError('Missing paint zones')
                models[n]=(m.vertices,m.faces)
            else:cover_data=(m.vertices,m.faces)
            p=folder/(n+'.npz');np.savez_compressed(p,**data)
            assets[n]={'sha256':digest(p),'vertices':len(m.vertices),'triangles':len(m.faces),'volume_mm3':float(s.Volume())}
        cover_positions={side:[x,y,SOLE_DATUM+.05] for side,(x,y) in CENTERS.items()}
        for side,pos in cover_positions.items():models['Tapa_'+side+'_CAD33']=(cover_data[0]+pos,cover_data[1])
        # Disjoint bounds or static 0.25mm occupancy; fail closed if a neighboring part overlaps.
        checks={}
        for n,(v,f) in models.items():
            checks[n]=screen(trimesh.Trimesh(v,f,process=False),{**refs,**{k:d for k,d in models.items() if k!=n}})
        base_locator=locator(*models[pn]);steel_errors=[]
        for x,y in CENTERS.values():
            for r in (0,2,4.8):
                for a in np.linspace(0,2*np.pi,16,endpoint=False):
                    q=hits(base_locator,x+r*np.cos(a),y+r*np.sin(a))
                    if len(q)!=2:raise ValueError('Missing steel seat')
                    steel_errors.append(abs(q[-1]-(TOP-STEEL_SEAT_DEPTH)))
        if max(steel_errors)>.02:raise ValueError('Invalid steel seat depth')
        info={**prev,'revision':'CAD33','platform_revision':'CAD33','boot_revision':'CAD33','status':'Optional display base; geometric candidate only; no physical or magnet retention approval','assets':assets,'boot_assets':names,'platform_asset':pn,'cover_asset':cn,'cover_positions_mm':cover_positions,'boot_pocket_checks':reports,'platform_sampled_overlaps':checks,'steel_seat_max_axial_error_mm':max(steel_errors),'platform_hardware':{'magnet_seat_mm':[MAGNET_SEAT_DIAMETER,MAGNET_SEAT_DEPTH],'cover_seat_mm':[COVER_SEAT_DIAMETER,COVER_SEAT_DEPTH],'cover_mm':[COVER_DIAMETER,COVER_THICKNESS],'steel_disk_nominal_mm':[STEEL_DIAMETER,STEEL_THICKNESS],'steel_seat_mm':[STEEL_SEAT_DIAMETER,STEEL_SEAT_DEPTH],'centers_xy_mm':CENTERS,'quantity_each':2,'retention':'Permanent secure bonding, measure actual hardware and test pull force; not a toy'} }
        (folder/'manifest.json').write_text(json.dumps(info,indent=2),encoding='utf-8')
        out.mkdir(exist_ok=False)
        for p in folder.iterdir():shutil.move(str(p),str(out/p.name))
        print(json.dumps(info,indent=2))
if __name__=='__main__':
    project=Path(__file__).resolve().parent.parent
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,default=project/'generated'/'CAD33');main(project,p.parse_args().output)
