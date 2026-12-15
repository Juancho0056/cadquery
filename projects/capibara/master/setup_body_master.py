"""R12C.18 Blender master: open in Text Editor and Run Script. Save .blend afterwards."""
import bpy, sys, json, types
from pathlib import Path
import numpy as np

def load_local_module(folder, name):
    """Always execute the exact source shipped with this setup, not a cached R12A module."""
    source = folder / (name + '.py')
    module = types.ModuleType(name)
    module.__file__ = str(source)
    previous = sys.modules.get(name)
    sys.modules[name] = module
    try:
        exec(compile(source.read_bytes(), str(source), 'exec'), module.__dict__)
    except Exception:
        if previous is None:
            sys.modules.pop(name, None)
        else:
            sys.modules[name] = previous
        raise
    return module

def run():
    text=bpy.context.space_data.text if bpy.context.space_data and bpy.context.space_data.type=='TEXT_EDITOR' else None
    path=Path(bpy.path.abspath(text.filepath)) if text and text.filepath else Path(__file__)
    folder=path.resolve().parent
    sys.path.insert(0,str(folder))
    shading = load_local_module(folder, 'fix_shading')
    body = load_local_module(folder, 'setup_body')
    controls = load_local_module(folder, 'body_controls')
    setup = body.setup
    CONTROLS, fields, HEAD = controls.CONTROLS, controls.fields, controls.HEAD
    root=setup(folder);root.name='Body_master_R12C18';root['revision']='R12C18';root['source_directory']=str(folder);root['status']='R12C.18 experimental tapered lower cavities; independent waist key; no active Boolean; not for printing'
    descriptions={'neck_height_mm':'Altura del cuello (mm); mueve la cabeza completa sin escalarla','head_forward_mm':'Avance de cabeza (mm), traslado rigido'}
    for key,(lo,hi) in CONTROLS.items():
        root[key]=0.0;root.id_properties_ui(key).update(min=lo,max=hi,soft_min=lo,soft_max=hi,description=descriptions[key])
    for ob in root.children:
        name=ob.name.split('.')[0]
        if name not in HEAD and name!='Body_upper':continue
        base=np.empty(len(ob.data.vertices)*3,dtype=np.float32);ob.data.vertices.foreach_get('co',base);base=base.reshape(-1,3)
        world=base.astype(float)+np.array(ob.location);d=fields(name,world)
        if name=='Body_upper':
            ob.shape_key_add(name='Basis',from_mix=False)
            for key,(lo,hi) in CONTROLS.items():
                sk=ob.shape_key_add(name=key,from_mix=False);sk.slider_min=lo;sk.slider_max=hi;sk.data.foreach_set('co',np.asarray(base+d[key],dtype=np.float32).ravel());sk.value=0
                drv=sk.driver_add('value').driver;drv.type='AVERAGE';var=drv.variables.new();var.name='control';var.type='SINGLE_PROP';var.targets[0].id=root;var.targets[0].data_path='["'+key+'"]'
            # Mark vertices untouched by all controls for inspection in Edit Mode.
            protected=np.flatnonzero(np.all(np.stack(list(d.values()))==0,axis=(0,2)))
            g=ob.vertex_groups.new(name='Protected_fixed_R12B');g.add(protected.tolist(),1.,'REPLACE')
        else:
            for axis,key,sign in [(1,'head_forward_mm',-1),(2,'neck_height_mm',1)]:
                origin=float(ob.location[axis]);drv=ob.driver_add('location',axis).driver;drv.type='SCRIPTED';var=drv.variables.new();var.name='control';var.type='SINGLE_PROP';var.targets[0].id=root;var.targets[0].data_path='["'+key+'"]';drv.expression=f'{origin:.12f}+({sign})*control'
    bpy.context.view_layer.update()
    # Apply the exact same successful standalone fix AFTER all shape keys and drivers.
    # Target this new root only, even if older masters coexist in the scene.
    parts = [ob for ob in root.children if ob.type == 'MESH' and ob.name.split('.')[0] in shading.NAMES]
    if len(parts) != 13 or {ob.name.split('.')[0] for ob in parts} != shading.NAMES:
        raise RuntimeError('R12C.18: no se encontraron las 13 piezas del maestro nuevo.')
    result = shading.fix_objects(parts)
    if len(result) != 13:
        raise RuntimeError('R12C.18: corrección de normales incompleta.')
    for ob in parts:
        ob['sharp_edges_R12B'] = result[ob.name]
    root['shading_revision'] = 'R12C18'
    root['shading_angle_deg'] = shading.ANGLE
    root['setup_revision'] = 'R12C.18'
    root['shading_parts_fixed'] = len(result)
    bpy.context.view_layer.update()
    print('R12C.18: corrección final de normales aplicada a 13/13 piezas:', result)
    # Built-in custom properties persist in .blend; no add-on installation needed.
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='PROPERTIES':area.spaces.active.context='OBJECT'
    print('R12C.18: select Body_master_R12C18 > Object Properties > Custom Properties. Zero = R12C.18.')
    return root
if __name__=='__main__':run()
