"""CAD06 assembly review in Blender: original S versus raised CAD06 + new gold CAD06."""
from pathlib import Path
import hashlib,io,json
import numpy as np
def main():
    import bpy
    from mathutils import Vector
    text=bpy.context.space_data.text if bpy.context.space_data and bpy.context.space_data.type=='TEXT_EDITOR' else None
    path=Path(bpy.path.abspath(text.filepath)).resolve() if text and text.filepath else Path(__file__).resolve()
    project=path.parent.parent;folder=project/'generated'/'CAD06'
    if not (folder/'manifest.json').exists():raise RuntimeError('Ejecutar build_arm_union_CAD06.py en PowerShell primero')
    m=json.loads((folder/'manifest.json').read_text(encoding='utf-8'))
    if m['revision']!='CAD06' or m['wrist_revision']!='CAD05':raise ValueError('Wrong manifest')
    def load(p,sha):
        raw=p.read_bytes()
        if hashlib.sha256(raw).hexdigest()!=sha:raise ValueError('Hash incorrecto: '+str(p))
        with np.load(io.BytesIO(raw),allow_pickle=False) as a:return a['vertices'],a['faces']
    originals=[load(project/'master'/'R13_04R_Antebrazo_L.npz','a843b4bfac3bbfacc8c0b0cfb9a21494ba19e0fb1a4356eb0b90aefb14de38e0'),load(project/'master'/'R13_04M_Union_L.npz','48599ff0bfced3b9cb2266daf1a726a96f2770c71b0ac8814d05daeca890331d')]
    candidates=[load(folder/(n+'.npz'),m['assets'][n]['sha256']) for n in ('Muneca_L_CAD05','Union_L_CAD06')]
    center=np.array([-45.,0.,42.])
    mats=[]
    for label,col,metal in [('CAD06 rojo',(.55,.045,.065,1),.12),('CAD06 dorado',(.78,.42,.055,1),.25)]:
        mat=bpy.data.materials.new(label);mat.diffuse_color=col;mat.use_nodes=True
        bs=mat.node_tree.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=col;bs.inputs['Metallic'].default_value=metal;bs.inputs['Roughness'].default_value=.43;mats.append(mat)
    meshes=[]
    for idx,pair in enumerate((originals,candidates)):
        group=[]
        for k,(v,f) in enumerate(pair):
            name=(['ORIGINAL_MUNECA','ORIGINAL_UNION'] if idx==0 else ['MUNECA_CAD05','UNION_CAD06'])[k]
            me=bpy.data.meshes.new(name);me.from_pydata((v-center).tolist(),[],f.tolist());me.update();me.materials.append(mats[k])
            if idx==0:
                for poly in me.polygons:poly.use_smooth=True
            group.append((name,me))
        meshes.append(group)
    scenes=[]
    for view,d,compare in [('Frente',(-1,0,0),True),('Tres_cuartos',(-1,-.8,.4),True),('Lateral',(0,-1,0),True),('Interior',(1,0,.6),True),('Ensamble',(-1,-.8,.4),False),('Acople_cuerpo',(1,.6,.15),False)]:
        scene=bpy.data.scenes.new('CAD06_'+view);scene.unit_settings.system='METRIC';scene.unit_settings.scale_length=.001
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
            label='ORIGINAL R13.04S' if i==0 else 'CONJUNTO CAD06'
            cu=bpy.data.curves.new(label,'FONT');cu.body=label;cu.align_x='CENTER';cu.size=1.8
            lbl=bpy.data.objects.new(label+'_rotulo',cu);scene.collection.objects.link(lbl);lbl.location=offset-up*23+forward*2;lbl.rotation_euler=rot.to_euler();lbl.hide_select=True

        if view=='Acople_cuerpo':
            # Load the nominal body only in this extra inspection scene.
            # Its source remains unmodified, and its position is the original
            # assembly origin, using the same display center as the armor.
            p=project/'master'/'Body_upper.obj'
            if p.exists():
                raw=p.read_bytes()
                expected='f132b96e9942e862715988bf0c16684c44310d84ac9ecedb40f0cbb25b9d592a'
                if hashlib.sha256(raw).hexdigest()!=expected:
                    print('CAD06: Body_upper not hydrated or mismatched; skipping body overlay')
                else:
                    vv=[];ff=[]
                    for line in raw.decode('utf-8').splitlines():
                        a=line.split()
                        if a and a[0]=='v':vv.append(list(map(float,a[1:4])))
                        elif a and a[0]=='f':ff.append([int(x.split('/')[0])-1 for x in a[1:]])
                    origin=np.array([-2.999966852712532e-08,4.8996881218954513e-08,64.53719464050191])
                    me=bpy.data.meshes.new('CUERPO_ORIGINAL_REFERENCIA')
                    me.from_pydata((np.asarray(vv)+origin-center).tolist(),[],ff);me.update()
                    mat=bpy.data.materials.new('Cuerpo referencia');mat.diffuse_color=(.45,.28,.15,1)
                    me.materials.append(mat)
                    ob=bpy.data.objects.new('CUERPO_ORIGINAL_OCULTAR_PARA_VER_IMAN',me)
                    scene.collection.objects.link(ob);ob.display_type='WIRE';ob.hide_render=True
                    ob.hide_select=True
                    ob['status']='Reference body at nominal assembly position; viewport wire overlay; hidden from render'

        cd=bpy.data.cameras.new(scene.name+'_Camera');cam=bpy.data.objects.new(scene.name+'_Camera',cd);scene.collection.objects.link(cam)
        cam.location=forward*130;cam.rotation_euler=rot.to_euler();cd.type='ORTHO';cd.ortho_scale=104 if compare else 70;cd.clip_end=500;scene.camera=cam
        for name,pos,energy,size in [('Key',forward*55+up*45-right*30,180000,60),('Fill',forward*50+right*40,95000,45),('Rim',-forward*30+up*30,120000,40)]:
            ld=bpy.data.lights.new(name,'AREA');ld.energy=energy;ld.shape='DISK';ld.size=size
            ob=bpy.data.objects.new(name,ld);scene.collection.objects.link(ob);ob.location=pos;ob.rotation_euler=(-ob.location).to_track_quat('-Z','Y').to_euler()
        scene['status']='CAD05 wrist unchanged + CAD06 gold union; no print approval';scenes.append(scene)
    if bpy.context.window:
        bpy.context.window.scene=scenes[3]
        for area in bpy.context.screen.areas:
            if area.type=='VIEW_3D':
                area.spaces.active.region_3d.view_perspective='CAMERA';area.spaces.active.overlay.show_overlays=False
    print('CAD06: original left, CAD05 wrist + CAD06 gold union right in each comparison camera. CAD06_Ensamble shows only the two new components.')
if __name__=='__main__':main()
