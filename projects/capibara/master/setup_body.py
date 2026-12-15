"""Load the complete editable body from local OBJ components. Blender 5.x, mm.
Non-destructive: creates a new collection, does not remove existing objects.
Run from the Text Editor. Save a .blend manually after inspecting the result.
"""
import json
from pathlib import Path
import bpy
from mathutils import Vector


def read_obj(path):
    vertices, faces = [], []
    for line in path.read_text().splitlines():
        fields = line.split()
        if not fields:
            continue
        if fields[0] == 'v':
            vertices.append(tuple(map(float, fields[1:4])))
        elif fields[0] == 'f':
            faces.append(tuple(int(x.split('/')[0])-1 for x in fields[1:]))
    if not vertices or not faces or any(min(f)<0 or max(f)>=len(vertices) for f in faces):
        raise ValueError(f'Invalid mesh: {path}')
    return vertices, faces


def setup(directory):
    directory=Path(directory)
    import sys
    sys.path.insert(0,str(directory))
    report=json.loads((directory/'Body_validation.json').read_text())
    names=[row['name'] for row in report['parts']]
    if len(names)!=13 or len(set(names))!=13:
        raise ValueError('Expected 13 uniquely named parts')
    # Validate source files before creating any scene objects.
    data=[]
    for row in report['parts']:
        v,f=read_obj(directory/(row['name']+'.obj'))
        if len(v)!=row['vertices'] or len(f)!=row['polygons']:
            raise ValueError('Unexpected source topology: '+row['name'])
        data.append((row,v,f))
    scene=bpy.context.scene
    collection=bpy.data.collections.new('Body_R12C18_Editable')
    scene.collection.children.link(collection)
    root=bpy.data.objects.new('Body_master',None)
    collection.objects.link(root)
    root.empty_display_type='PLAIN_AXES';root.empty_display_size=8
    root['revision']='R12C18'
    root['units']='mm'
    root['status']='Editable mesh assembly; inspection only; interfaces not certified'
    root['magnet_diameter_mm']=6.0;root['magnet_thickness_mm']=2.7
    root['nominal_slot_width_mm']=6.2;root['nominal_slot_gap_mm']=2.8
    root['warning']='Whole-model scale also changes magnet cavities; do not use as fabrication scaling.'
    materials={}
    for name,c in [('Body',(.73,.54,.35,1)),('Muzzle',(.50,.33,.19,1)),('Face',(.19,.13,.10,1))]:
        m=bpy.data.materials.new('R12B_'+name);m.diffuse_color=c;materials[name]=m
    for row,v,f in data:
        name=row['name'];m=bpy.data.meshes.new(name+'_mesh');m.from_pydata(v,[],f);m.update()
        # Do not weld vertices: the source repairs intentionally split disconnected fans.
        ob=bpy.data.objects.new(name,m);collection.objects.link(ob);ob.parent=root
        ob.location=Vector(row['assembly_origin_mm']);ob['source']=row['source'];ob['status']='Inspection only'
        ob['local_origin_mm']=row['assembly_origin_mm'];ob['closed_mesh_offline']=row['closed']
        mat='Face' if name=='Nose_mouth' or name.startswith('Eye_') else 'Body' if name.startswith(('Body_','Ear_')) else 'Muzzle'
        m.materials.append(materials[mat]);ob.color=materials[mat].diffuse_color
        from fix_shading import fix_mesh
        ob['sharp_edges_R12B']=fix_mesh(m,name=name,origin=row['assembly_origin_mm'])
        ob['polygon_count']=len(f)
    scene.unit_settings.system='METRIC';scene.unit_settings.scale_length=.001;scene.unit_settings.length_unit='MILLIMETERS'
    for ob in bpy.context.selected_objects:ob.select_set(False)
    root.select_set(True);bpy.context.view_layer.objects.active=root
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':
                s=area.spaces.active;s.shading.color_type='MATERIAL';s.region_3d.view_location=Vector((0,0,report['assembly_extent_mm'][2]/2));s.region_3d.view_distance=180
    txt=bpy.data.texts.new('Body_R12C18_validation.json');txt.write(json.dumps(report,indent=2))
    print('R12B: 13 independent parts imported; save as .blend manually. No fabrication validation.')
    return root

if __name__=='__main__':
    text=bpy.context.space_data.text if bpy.context.space_data and bpy.context.space_data.type=='TEXT_EDITOR' else None
    path=Path(bpy.path.abspath(text.filepath)) if text and text.filepath else Path(__file__)
    setup(path.resolve().parent)
