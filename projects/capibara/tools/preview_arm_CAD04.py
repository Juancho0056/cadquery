"""CAD04 assembly review in Blender: original S versus unchanged CAD03 + new gold CAD04."""
from pathlib import Path
import hashlib,io,json
import numpy as np
def main():
    import bpy
    from mathutils import Vector
    text=bpy.context.space_data.text if bpy.context.space_data and bpy.context.space_data.type=='TEXT_EDITOR' else None
    path=Path(bpy.path.abspath(text.filepath)).resolve() if text and text.filepath else Path(__file__).resolve()
    project=path.parent.parent;folder=project/'generated'/'CAD04'
    if not (folder/'manifest.json').exists():raise RuntimeError('Ejecutar build_arm_union_CAD04.py en PowerShell primero')
    m=json.loads((folder/'manifest.json').read_text(encoding='utf-8'))
    if m['revision']!='CAD04' or m['wrist_revision']!='CAD03':raise ValueError('Wrong manifest')
    def load(p,sha):
        raw=p.read_bytes()
        if hashlib.sha256(raw).hexdigest()!=sha:raise ValueError('Hash incorrecto: '+str(p))
        with np.load(io.BytesIO(raw),allow_pickle=False) as a:return a['vertices'],a['faces']
    originals=[load(project/'master'/'R13_04R_Antebrazo_L.npz','a843b4bfac3bbfacc8c0b0cfb9a21494ba19e0fb1a4356eb0b90aefb14de38e0'),load(project/'master'/'R13_04M_Union_L.npz','48599ff0bfced3b9cb2266daf1a726a96f2770c71b0ac8814d05daeca890331d')]
    candidates=[load(folder/(n+'.npz'),m['assets'][n]['sha256']) for n in ('Muneca_L_CAD03','Union_L_CAD04')]
    center=np.array([-45.,0.,42.])
    mats=[]
    for label,col,metal in [('CAD04 rojo',(.55,.045,.065,1),.12),('CAD04 dorado',(.78,.42,.055,1),.25)]:
        mat=bpy.data.materials.new(label);mat.diffuse_color=col;mat.use_nodes=True
        bs=mat.node_tree.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=col;bs.inputs['Metallic'].default_value=metal;bs.inputs['Roughness'].default_value=.43;mats.append(mat)
    meshes=[]
    for idx,pair in enumerate((originals,candidates)):
        group=[]
        for k,(v,f) in enumerate(pair):
            name=(['ORIGINAL_MUNECA','ORIGINAL_UNION'] if idx==0 else ['MUNECA_CAD03','UNION_CAD04'])[k]
            me=bpy.data.meshes.new(name);me.from_pydata((v-center).tolist(),[],f.tolist());me.update();me.materials.append(mats[k])
            if idx==0:
                for poly in me.polygons:poly.use_smooth=True
            group.append((name,me))
        meshes.append(group)
    scenes=[]
    for view,d,compare in [('Frente',(-1,0,0),True),('Tres_cuartos',(-1,-.8,.4),True),('Lateral',(0,-1,0),True),('Interior',(1,0,.6),True),('Ensamble',(-1,-.8,.4),False)]:
        scene=bpy.data.scenes.new('CAD04_'+view);scene.unit_settings.system='METRIC';scene.unit_settings.scale_length=.001
        scene.render.engine='BLENDER_EEVEE';scene.render.resolution_x=1600;scene.render.resolution_y=1000;scene.render.resolution_percentage=100
        scene.world=bpy.data.worlds.new(scene.name+'_World');scene.world.use_nodes=True
        bg=scene.world.node_tree.nodes.get('Background');bg.inputs[0].default_value=(.12,.12,.12,1);bg.inputs[1].default_value=.6
        forward=Vector(d).normalized();rot=(-forward).to_track_quat('-Z','Y');right=rot@Vector((1,0,0));up=rot@Vector((0,1,0))
        for i in ([0,1] if compare else [1]):
            offset=right*(-24 if i==0 else 24) if compare else Vector((0,0,0))
            for name,me in meshes[i]:
                ob=bpy.data.objects.new(name,me);scene.collection.objects.link(ob);ob.location=offset
                ob['assembly_center_mm']=center.tolist();ob['display_offset_mm']=list(offset)
                ob['status']='Original fixed' if i==0 else 'Separate candidate, actual assembly coordinates'
                if i==0:
                    ob.hide_select=True;ob.lock_location=(True,)*3;ob.lock_rotation=(True,)*3;ob.lock_scale=(True,)*3
            label='ORIGINAL R13.04S' if i==0 else 'CAD03 + UNION CAD04'
            cu=bpy.data.curves.new(label,'FONT');cu.body=label;cu.align_x='CENTER';cu.size=1.8
            lbl=bpy.data.objects.new(label+'_rotulo',cu);scene.collection.objects.link(lbl);lbl.location=offset-up*23+forward*2;lbl.rotation_euler=rot.to_euler();lbl.hide_select=True
        cd=bpy.data.cameras.new(scene.name+'_Camera');cam=bpy.data.objects.new(scene.name+'_Camera',cd);scene.collection.objects.link(cam)
        cam.location=forward*130;cam.rotation_euler=rot.to_euler();cd.type='ORTHO';cd.ortho_scale=104 if compare else 70;cd.clip_end=500;scene.camera=cam
        for name,pos,energy,size in [('Key',forward*55+up*45-right*30,180000,60),('Fill',forward*50+right*40,95000,45),('Rim',-forward*30+up*30,120000,40)]:
            ld=bpy.data.lights.new(name,'AREA');ld.energy=energy;ld.shape='DISK';ld.size=size
            ob=bpy.data.objects.new(name,ld);scene.collection.objects.link(ob);ob.location=pos;ob.rotation_euler=(-ob.location).to_track_quat('-Z','Y').to_euler()
        scene['status']='CAD03 unchanged + independent CAD04 union; no print approval';scenes.append(scene)
    if bpy.context.window:
        bpy.context.window.scene=scenes[1]
        for area in bpy.context.screen.areas:
            if area.type=='VIEW_3D':
                area.spaces.active.region_3d.view_perspective='CAMERA';area.spaces.active.overlay.show_overlays=False
    print('CAD04: original left, CAD03 + gold union right in each comparison camera. CAD04_Ensamble shows only the two new components.')
if __name__=='__main__':main()
