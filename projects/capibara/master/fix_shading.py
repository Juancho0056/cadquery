"""R12B: restore mechanical creases while retaining organic smooth shading.
Blender 4.1+ / 5.x. Run on R12A/R12B scene; no topology or coordinate edits.
"""
import bpy
import json
from pathlib import Path
import numpy as np
from math import cos, radians
NAMES={'Body_upper','Body_lower','Muzzle','Nose_mouth','Ear_L','Ear_R','Eye_L','Eye_R','Hand_L','Hand_R','Foot_L','Foot_R','Waist_key'}
ANGLE=35.0

def fix_mesh(mesh, angle=ANGLE, name=None, origin=None):
    mesh.update()
    # One entry for each polygon corner, using Blender's actual mesh edge indices.
    nloops=len(mesh.loops); npolys=len(mesh.polygons); nedges=len(mesh.edges)
    edges=np.empty(nloops,dtype=np.int32); mesh.loops.foreach_get('edge_index',edges)
    counts=np.empty(npolys,dtype=np.int32); mesh.polygons.foreach_get('loop_total',counts)
    owners=np.repeat(np.arange(npolys,dtype=np.int32),counts)
    normals=np.empty(npolys*3,dtype=np.float32);mesh.polygons.foreach_get('normal',normals);normals=normals.reshape(-1,3)
    order=np.argsort(edges,kind='stable'); multiplicity=np.bincount(edges,minlength=nedges); starts=np.r_[0,np.cumsum(multiplicity[:-1])]
    paired=np.flatnonzero(multiplicity==2); j=starts[paired];a=normals[owners[order[j]]];b=normals[owners[order[j+1]]]
    sharp=multiplicity!=2;sharp[paired]=np.einsum('ij,ij->i',a,b)<cos(radians(angle))
    attr=mesh.attributes.get('sharp_edge')
    if attr is None:attr=mesh.attributes.new(name='sharp_edge',type='BOOLEAN',domain='EDGE')
    attr.data.foreach_set('value',sharp)
    # Mechanical cap surfaces are deliberately flat, rather than relying only on a crease angle.
    smooth=np.full(npolys,name!='Waist_key',dtype=bool)
    if name in {'Body_upper','Body_lower','Muzzle'} and origin is not None:
        # Blender foreach_get uses float32 buffers for vertex coordinates.
        co=np.empty(len(mesh.vertices)*3,dtype=np.float32);mesh.vertices.foreach_get('co',co)
        world=co.reshape(-1,3).astype(float)+np.array(origin,dtype=float)
        vi=np.empty(nloops,dtype=np.int32);mesh.loops.foreach_get('vertex_index',vi)
        x,y,z=world[vi].T;starts_poly=np.r_[0,np.cumsum(counts[:-1])]
        def every(condition):return np.logical_and.reduceat(condition,starts_poly)
        waist=23.2711958 if name=='Body_upper' else 23.2719958
        flat=every(np.abs(z-waist)<0.0001) if name.startswith('Body_') else np.zeros(npolys,dtype=bool)
        h=y+.08*(z-76)
        if name=='Muzzle':
            flat|=every((np.abs(h+29.58)<.003)|(np.abs(h+30.4)<.0001))
            flat|=every((h>=-29.583)&(np.abs(x)<6.0)&(z>67)&(z<88))
        if name=='Body_upper':
            flat|=every((h>=-29.481)&(h<-22.1)&(np.abs(x)<6.0)&(z>67)&(z<90))
        if name=='Body_upper':
            flat|=every((np.abs(y+.08*(z-76)+29.48)<.06)&(np.abs(x)<14)&(z>60)&(z<93))
            for side in [-1,1]:
                t=(side*(x-side*37)+(z-38.5))/np.sqrt(2)
                n=(-side*(x-side*37)+(z-38.5))/np.sqrt(2)
                flat|=every((n>-.26)&(n<-.16)&(np.abs(t)<6)&(np.abs(y-2)<5))
        if name=='Body_upper':
            seat_report=json.loads(Path(__file__).with_name('R12C14_Report.json').read_text())
            wp=world[vi]
            new_report=json.loads(Path(__file__).with_name('R12C17B_Report.json').read_text())
            for seat in seat_report['seats']+new_report['seats']:
                n=np.asarray(seat['normal']);d=wp-np.asarray(seat['center']);t=d@n
                r=np.sqrt(np.maximum(0,np.einsum('ij,ij->i',d,d)-t*t))
                flat |= every((np.abs(t)<0.0002)&(r<3.101))
                flat |= every((np.abs(t+2.8)<0.0002)&(r>3.399)&(r<4.701))
        if name=='Body_lower':
            flat |= every(np.abs(z-(23.2719955-8.4))<0.0001) & every(np.abs(x)>16.9)
        smooth[flat]=False
    mesh.polygons.foreach_set('use_smooth',smooth)
    mesh.update();return int(sharp.sum())

def fix_objects(objects):
    result={}
    for ob in objects:
        name=ob.name.split('.')[0]
        if ob.type=='MESH' and name in NAMES:
            result[ob.name]=fix_mesh(ob.data,name=name,origin=ob.get('local_origin_mm',ob.location));ob['R12B_sharp_angle_deg']=ANGLE
    return result

def run():
    selected=bpy.context.view_layer.objects.active
    # Prefer selected master, otherwise only a uniquely identifiable master.
    root=selected if selected and selected.get('revision') in {'R11P','R12A','R12B','R12C1','R12C2','R12C3','R12C4','R12C5','R12C18'} else None
    if root is None:
        roots=[o for o in bpy.context.scene.objects if o.type=='EMPTY' and o.get('revision') in {'R11P','R12A','R12B','R12C1','R12C2','R12C3','R12C4','R12C5','R12C18'}]
        if len(roots)!=1:raise RuntimeError('Selecciona el objeto maestro del cuerpo (R12A/R12B).')
        root=roots[0]
    if len([o for o in root.children if o.type=='MESH' and o.name.split('.')[0] in NAMES])!=13:raise RuntimeError('Se esperaban 13 piezas del maestro seleccionado.')
    result=fix_objects(root.children);root['shading_revision']='R12C18';root['shading_angle_deg']=ANGLE
    print('R12B: aristas marcadas por pieza:',result)
    return result
if __name__=='__main__':run()
