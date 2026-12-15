"""AD: fixed original S / new AD, independent comparison scenes."""
from pathlib import Path
import hashlib,io,json
import numpy as np

def main():
    import bpy
    from mathutils import Vector
    text=bpy.context.space_data.text if bpy.context.space_data and bpy.context.space_data.type=='TEXT_EDITOR' else None
    path=Path(bpy.path.abspath(text.filepath)).resolve() if text and text.filepath else Path(__file__).resolve()
    project=path.parent.parent;folder=project/'generated'/'R13_04AD'
    if not (folder/'manifest.json').exists():raise RuntimeError('Run build_wrist_R13_04AD.py in system Python first')
    manifest=json.loads((folder/'manifest.json').read_text(encoding='utf-8'))
    sha='a843b4bfac3bbfacc8c0b0cfb9a21494ba19e0fb1a4356eb0b90aefb14de38e0'
    if manifest['revision']!='R13.04AD' or manifest['source_left_sha256']!=sha:raise ValueError('Wrong AD manifest')
    def load(path,expected):
        raw=path.read_bytes()
        if hashlib.sha256(raw).hexdigest()!=expected:raise ValueError('Hash mismatch: '+str(path))
        with np.load(io.BytesIO(raw),allow_pickle=False) as a:return a['vertices'],a['faces']
    v,f=load(project/'master'/'R13_04R_Antebrazo_L.npz',sha);w,g=load(folder/'forearm_L_candidate.npz',manifest['asset_sha256'])
    if len(w)!=manifest['vertices'] or len(g)!=manifest['faces']:raise ValueError('AD count mismatch')
    center=(v.min(0)+v.max(0))/2
    red=bpy.data.materials.new('AD common red');red.diffuse_color=(.55,.045,.065,1);red.use_nodes=True
    bs=red.node_tree.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=red.diffuse_color;bs.inputs['Roughness'].default_value=.42
    meshes=[]
    for label,a,b in [('REFERENCIA ORIGINAL R13.04S',v,f),('CANDIDATA R13.04AD',w,g)]:
        me=bpy.data.meshes.new(label);me.from_pydata((a-center).tolist(),[],b.tolist());me.update()
        me.materials.append(red)
        for p in me.polygons:p.use_smooth=True
        meshes.append((label,me))
    scenes=[]
    for view,d in [('Frente',(-1,0,0)),('Tres_cuartos',(-1,-.65,.3)),('Interior',(1,0,.75)),('Base',(0,0,-1))]:
        scene=bpy.data.scenes.new('R13_04AD_'+view);scene.unit_settings.system='METRIC';scene.unit_settings.scale_length=.001
        scene.render.engine='BLENDER_EEVEE';scene.render.resolution_x=1600;scene.render.resolution_y=900;scene.render.resolution_percentage=100
        scene.world=bpy.data.worlds.new(scene.name+'_World');scene.world.use_nodes=True
        bg=scene.world.node_tree.nodes.get('Background');bg.inputs[0].default_value=(.12,.12,.12,1);bg.inputs[1].default_value=.6
        forward=Vector(d).normalized();rot=(-forward).to_track_quat('-Z','Y');right=rot@Vector((1,0,0));up=rot@Vector((0,1,0))
        for i,(label,me) in enumerate(meshes):
            offset=right*(-22 if i==0 else 22)
            ob=bpy.data.objects.new(label,me);scene.collection.objects.link(ob);ob.location=offset
            ob['assembly_center_mm']=center.tolist();ob['display_offset_mm']=list(offset)
            ob['status']='Reference S' if i==0 else 'Visual candidate AD, not print approved'
            if i==0:ob.hide_select=True;ob.lock_location=(True,)*3;ob.lock_rotation=(True,)*3;ob.lock_scale=(True,)*3
            cu=bpy.data.curves.new(label,'FONT');cu.body=label;cu.align_x='CENTER';cu.size=1.65
            lbl=bpy.data.objects.new(label+'_rotulo',cu);scene.collection.objects.link(lbl);lbl.location=offset-up*19+forward*2;lbl.rotation_euler=rot.to_euler();lbl.hide_select=True
        cd=bpy.data.cameras.new(scene.name+'_Camera');cam=bpy.data.objects.new(scene.name+'_Camera',cd);scene.collection.objects.link(cam)
        cam.location=forward*115;cam.rotation_euler=rot.to_euler();cd.type='ORTHO';cd.ortho_scale=94;cd.clip_end=500;scene.camera=cam
        for name,pos,energy,size in [('Key',forward*40+up*35-right*25,120000,45),('Fill',forward*35+right*35,65000,38),('Rim',-forward*20+up*25,85000,30)]:
            ld=bpy.data.lights.new(name,'AREA');ld.energy=energy;ld.shape='DISK';ld.size=size
            ob=bpy.data.objects.new(name,ld);scene.collection.objects.link(ob);ob.location=pos;ob.rotation_euler=(-ob.location).to_track_quat('-Z','Y').to_euler()
        scene['status']='Original S fixed; AD annular replacement; visual only';scenes.append(scene)
    if bpy.context.window:
        bpy.context.window.scene=scenes[0]
        for area in bpy.context.screen.areas:
            if area.type=='VIEW_3D':
                area.spaces.active.region_3d.view_perspective='CAMERA';area.spaces.active.overlay.show_overlays=False
    print('AD: S fixed left, AD right in every camera; original retained.')
if __name__=='__main__':main()
