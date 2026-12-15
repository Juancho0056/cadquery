"""R13.04AA visual comparison; run in Blender after build_wrist_R13_04AA.py."""
from pathlib import Path
import hashlib,io,json
import numpy as np
import bpy
from mathutils import Vector

def main():
    text=bpy.context.space_data.text if bpy.context.space_data and bpy.context.space_data.type=='TEXT_EDITOR' else None
    script=Path(bpy.path.abspath(text.filepath)).resolve() if text and text.filepath else Path(__file__).resolve()
    project=script.parent.parent;master=project/'master';folder=project/'generated'/'R13_04AA'
    if not (folder/'manifest.json').exists():raise RuntimeError('Run build_wrist_R13_04AA.py in system Python first')
    manifest=json.loads((folder/'manifest.json').read_text(encoding='utf-8'))
    if manifest['revision']!='R13.04AA':raise ValueError('Wrong candidate')
    def load(path,expected):
        raw=path.read_bytes()
        if hashlib.sha256(raw).hexdigest()!=expected:raise ValueError('Wrong NPZ: '+str(path))
        with np.load(io.BytesIO(raw),allow_pickle=False) as a:return a['vertices'],a['faces']
    vl,fl=load(master/'R13_04R_Antebrazo_L.npz',manifest['source_left_sha256'])
    vr,fr=load(master/'R13_04S_Antebrazo_R.npz',manifest['source_right_sha256'])
    w,g=load(folder/'forearm_L_candidate.npz',manifest['asset_sha256'])
    if not np.array_equal(vl*[-1,1,1],vr) or not np.array_equal(fl[:,[0,2,1]],fr):raise ValueError('Mirror mismatch')
    if len(w)!=manifest['vertices'] or len(g)!=manifest['faces']:raise ValueError('Unexpected candidate counts')
    red=bpy.data.materials.new('R13_04AA_Rojo');red.diffuse_color=(.55,.045,.065,1);red.use_nodes=True
    bs=red.node_tree.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=red.diffuse_color;bs.inputs['Roughness'].default_value=.42
    scenes=[]
    for side,src,f,sign in [('L',vl,fl,1),('R',vr,fr,-1)]:
        new=w*[sign,1,1];nf=g if sign==1 else g[:,[0,2,1]]
        for view,d in [('Exterior',(-sign,0,0)),('Interior',(sign,0,1)),('Lateral',(0,-1,.35))]:
            scene=bpy.data.scenes.new(f'R13_04AA_{side}_{view}')
            scene.unit_settings.system='METRIC';scene.unit_settings.scale_length=.001;scene.render.engine='BLENDER_EEVEE'
            scene.render.resolution_x=1400;scene.render.resolution_y=850;scene.render.resolution_percentage=100
            scene.world=bpy.data.worlds.new(scene.name+'_World');scene.world.use_nodes=True
            scene.world.node_tree.nodes.get('Background').inputs[0].default_value=(.12,.12,.12,1);scene.world.node_tree.nodes.get('Background').inputs[1].default_value=.6
            forward=Vector(d).normalized();rotation=(-forward).to_track_quat('-Z','Y');right=rotation@Vector((1,0,0));up=rotation@Vector((0,1,0));center=(src.min(0)+src.max(0))/2
            for label,verts,faces,offset in [('Original R13.04S',src,f,-right*19),('Carcasa R13.04AA',new,nf,right*19)]:
                me=bpy.data.meshes.new(label);me.from_pydata((verts-center).tolist(),[],faces.tolist());me.update()
                ob=bpy.data.objects.new(label,me);scene.collection.objects.link(ob);ob.location=offset;ob['assembly_center_mm']=center.tolist();ob['status']='Visual only'
                me.materials.append(red)
                for poly in me.polygons:poly.use_smooth=True
                cu=bpy.data.curves.new(label,'FONT');cu.body=label;cu.align_x='CENTER';cu.size=2.05
                ob=bpy.data.objects.new(label+'_rotulo',cu);scene.collection.objects.link(ob);ob.location=offset-up*19+forward*2;ob.rotation_euler=rotation.to_euler()
            cd=bpy.data.cameras.new(scene.name+'_Camera');cam=bpy.data.objects.new(scene.name+'_Camera',cd);scene.collection.objects.link(cam);cam.location=forward*115;cam.rotation_euler=rotation.to_euler();cd.type='ORTHO';cd.ortho_scale=82;cd.clip_end=500;scene.camera=cam
            for name,pos,energy,size in [('Key',forward*40+up*35-right*25,120000,45),('Fill',forward*35+right*35,65000,38),('Rim',-forward*20+up*25,85000,30)]:
                ld=bpy.data.lights.new(name,'AREA');ld.energy=energy;ld.shape='DISK';ld.size=size;ob=bpy.data.objects.new(name,ld);scene.collection.objects.link(ob);ob.location=pos;ob.rotation_euler=(-ob.location).to_track_quat('-Z','Y').to_euler()
            scene['status']='R13.04AA visual only; peg and interior still need validation';scenes.append(scene)
    if bpy.context.window:
        bpy.context.window.scene=scenes[0]
        for area in bpy.context.screen.areas:
            if area.type=='VIEW_3D':
                area.spaces.active.region_3d.view_perspective='CAMERA';area.spaces.active.overlay.show_overlays=False
    print('R13.04AA: six comparisons; original assembly retained. Not approved for printing.')
if __name__=='__main__':main()
