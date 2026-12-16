"""Blender inspection scenes for CAD35, with explicit CAD34 reference mode.

Open this file in Blender's Text Editor and Run Script. In background:
blender -b --python projects/capibara/tools/preview_head_CAD35.py -- --save
Use --baseline to inspect CAD34 when CAD35 has not been built.
No STL export, body edits, or changes to existing Blender scenes.
"""
import argparse
import json
import sys
from pathlib import Path
import numpy as np
import bpy
from mathutils import Vector


def script_path():
    area=bpy.context.space_data
    if area and area.type=='TEXT_EDITOR' and area.text and area.text.filepath:
        return Path(bpy.path.abspath(area.text.filepath)).resolve()
    return Path(__file__).resolve()


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--baseline',action='store_true')
    p.add_argument('--save',action='store_true')
    args=p.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    here=script_path()
    sys.path.insert(0,str(here.parent))
    from cad07_body_reference import body,npz
    project=here.parent.parent
    generated=project/'generated'
    folder=generated/'CAD35'
    prior=json.loads((generated/'CAD34'/'manifest.json').read_text(encoding='utf-8'))
    if prior['revision']!='CAD34':
        raise ValueError('Wrong baseline')
    baseline=args.baseline
    candidate=None
    if not baseline:
        path=folder/'head_candidate.json'
        if not path.exists():
            raise FileNotFoundError('No CAD35 candidate; run build_head_assembly_CAD35.py --build, or use --baseline')
        candidate=json.loads(path.read_text(encoding='utf-8'))
        if candidate['revision']!='CAD35' or candidate['unchanged_baseline']!='CAD34':
            raise ValueError('Wrong candidate provenance')
    revision='CAD34' if baseline else 'CAD35'
    data={}
    labels={}
    roles=prior['head_assets']
    def add(role,name,source,sha):
        path=source/(name+'.npz')
        data[role]=npz(path,sha)
        if role.endswith('mask'):
            with np.load(path,allow_pickle=False) as a:
                label=a['materials']
            if len(label)!=len(data[role][1]) or not np.isin(label,[0,1]).all():
                raise ValueError('Invalid eye material')
            labels[role]=label
    for role,name in roles.items():
        source=generated/('CAD34' if role=='helmet' else 'CAD32')
        add('old_'+role,name,source,prior['assets'][name]['sha256'])
        if candidate and role in ('helmet','mask'):
            item=candidate['assets'][role]
            add(role,item['name'],folder,item['sha256'])
        else:
            data[role]=data['old_'+role]
            if 'old_'+role in labels:
                labels[role]=labels['old_'+role]
    refs=body(project/'master')
    for role in ('Body_upper','Muzzle','Nose_mouth','Ear_L','Ear_R','Eye_L','Eye_R'):
        data[role]=refs[role]

    def mat(name,color):
        m=bpy.data.materials.new(revision+' '+name)
        m.diffuse_color=(*color,1)
        m.use_nodes=True
        bs=m.node_tree.nodes.get('Principled BSDF')
        bs.inputs['Base Color'].default_value=m.diffuse_color
        bs.inputs['Roughness'].default_value=.48
        return m
    red=mat('rojo',(.56,.045,.065))
    gold=mat('amarillo',(.78,.42,.055))
    white=mat('ojos mascara',(.95,.97,1))
    skin=mat('cuerpo',(.52,.31,.15))
    dark=mat('nariz y ojos',(.10,.05,.03))
    meshes={}
    for role,(v,f) in data.items():
        me=bpy.data.meshes.new(revision+' '+role)
        me.from_pydata(v.tolist(),[],f.tolist());me.update()
        material=(dark if role.startswith('Eye') or role=='Nose_mouth' else skin) if role in refs else red if role.endswith('helmet') else gold
        me.materials.append(material)
        if role in labels:
            me.materials.append(white)
            for poly in me.polygons:
                poly.material_index=int(labels[role][poly.index])
        for poly in me.polygons:
            poly.use_smooth=True
        if role not in refs:
            me.set_sharp_from_angle(angle=.3839724354387525)
        meshes[role]=me

    head=('helmet','mask','discL','discR')
    face=('Body_upper','Muzzle','Nose_mouth','Ear_L','Ear_R','Eye_L','Eye_R')
    # All model coordinates preserved except the clearly labeled exploded view.
    views=[
        ('Montado_frontal',head+face,(0,-1,.05),(0,0,79),94,0),
        ('Montado_oblicuo',head+face,(.75,-1,.2),(0,0,79),94,0),
        ('Sin_mascara',('helmet','discL','discR')+face,(0,-1,.08),(0,0,79),94,0),
        ('Mascara_exterior',('mask',),(0,-1,.08),(0,-26,84),64,0),
        ('Mascara_interior',('mask',),(0,1,.12),(0,-26,84),64,0),
        ('Casco_interior',('helmet',),(0,-1,-.28),(0,0,85),80,0),
        ('Casco_posterior',('helmet','discL','discR'),(0,1,.1),(0,0,85),80,0),
        ('Separacion_visual',head,(.9,-1,.2),(0,-15,84),105,-30),
        ('Referencia_CAD34',('old_helmet','old_mask','old_discL','old_discR'),(.75,-1,.2),(0,0,84),82,0),
    ]
    scenes=[]
    for label,roles,direction,center,scale,explode in views:
        scene=bpy.data.scenes.new(revision+'_'+label)
        scene.unit_settings.system='METRIC';scene.unit_settings.scale_length=.001
        scene.render.engine='BLENDER_EEVEE'
        scene.render.resolution_x=1400;scene.render.resolution_y=1050
        scene.render.resolution_percentage=100
        scene.world=bpy.data.worlds.new(scene.name+'_World')
        scene.world.use_nodes=True
        bg=scene.world.node_tree.nodes.get('Background')
        bg.inputs[0].default_value=(.15,.15,.15,1);bg.inputs[1].default_value=.65
        col=bpy.data.collections.new(scene.name+'_Piezas')
        scene.collection.children.link(col)
        for role in roles:
            ob=bpy.data.objects.new(role,meshes[role]);col.objects.link(ob)
            ob['revision']=('CAD34 reference' if role.startswith('old_') else revision)
            if role in refs or role.startswith('old_'):
                ob.hide_select=True;ob.lock_location=(True,)*3;ob.lock_rotation=(True,)*3;ob.lock_scale=(True,)*3
            if role=='mask' and explode:
                ob.location.y=explode
                ob['visual_offset_mm']=explode
        center=Vector(center);forward=Vector(direction).normalized()
        rot=(-forward).to_track_quat('-Z','Y')
        right=rot@Vector((1,0,0));up=rot@Vector((0,1,0))
        cd=bpy.data.cameras.new(scene.name+'_Camera')
        cam=bpy.data.objects.new(scene.name+'_Camera',cd);scene.collection.objects.link(cam)
        cam.location=center+forward*220;cam.rotation_euler=rot.to_euler()
        cd.type='ORTHO';cd.ortho_scale=scale;cd.clip_end=700;scene.camera=cam
        for title,pos,energy,size in [('Key',forward*80+up*65-right*40,450000,80),('Fill',forward*60+right*65,220000,65),('Rim',-forward*45+up*50,280000,55)]:
            ld=bpy.data.lights.new(title,'AREA');ld.energy=energy;ld.shape='DISK';ld.size=size
            ob=bpy.data.objects.new(title,ld);scene.collection.objects.link(ob)
            ob.location=center+pos;ob.rotation_euler=(center-ob.location).to_track_quat('-Z','Y').to_euler()
        scene['status']='CAD34 reference only' if baseline else 'CAD35 sampled candidate; physical trial pending'
        if candidate:
            scene['sampled_removal']=json.dumps(candidate.get('removal',{}))
        scenes.append(scene)
    if bpy.context.window:
        bpy.context.window.scene=scenes[0]
        for area in bpy.context.screen.areas:
            if area.type=='VIEW_3D':
                area.spaces.active.region_3d.view_perspective='CAMERA'
                area.spaces.active.overlay.show_overlays=False
    if args.save:
        out=generated/revision/(revision+'_head_review.blend')
        if out.exists():
            raise FileExistsError(out)
        bpy.ops.wm.save_as_mainfile(filepath=str(out))
    print(revision+': '+str(len(scenes))+' head inspection scenes; no print approval')


if __name__=='__main__':
    main()
