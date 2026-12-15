"""Review AC against untouched original S. No new geometry revision.
Blender Scripting > Open > Alt+P. Fixed original on left in every camera view.
"""
from pathlib import Path
import hashlib, io, json, importlib.util
import numpy as np

ORIGINAL_SHA='a843b4bfac3bbfacc8c0b0cfb9a21494ba19e0fb1a4356eb0b90aefb14de38e0'

def read_npz(path,expected):
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=expected:
        raise ValueError('Hash incorrecto: '+str(path))
    with np.load(io.BytesIO(raw),allow_pickle=False) as a:
        v,f=a['vertices'],a['faces']
    if v.ndim!=2 or v.shape[1]!=3 or f.ndim!=2 or f.shape[1]!=3 or not np.issubdtype(f.dtype,np.integer) or not np.isfinite(v).all() or f.min()<0 or f.max()>=len(v):
        raise ValueError('Malla incorrecta: '+str(path))
    return v,f

def main():
    import bpy
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    text=bpy.context.space_data.text if bpy.context.space_data and bpy.context.space_data.type=='TEXT_EDITOR' else None
    path=Path(bpy.path.abspath(text.filepath)).resolve() if text and text.filepath else Path(__file__).resolve()
    project=path.parent.parent
    folder=project/'generated'/'R13_04AA'
    manifest=json.loads((folder/'manifest.json').read_text(encoding='utf-8'))
    if manifest['revision']!='R13.04AA' or manifest['source_left_sha256']!=ORIGINAL_SHA:
        raise ValueError('Referencia AA incorrecta')
    original,of=read_npz(project/'master'/'R13_04R_Antebrazo_L.npz',ORIGINAL_SHA)
    v,f=read_npz(folder/'forearm_L_candidate.npz',manifest['asset_sha256'])
    if v.shape!=(manifest['vertices'],3) or f.shape!=(manifest['faces'],3):
        raise ValueError('Inventario AA incorrecto')
    spec=importlib.util.spec_from_file_location('wrist_ac_model',path.parent/'preview_wrist_R13_04AC.py')
    ac=importlib.util.module_from_spec(spec);spec.loader.exec_module(ac)
    def tree(a):return BVHTree.FromPolygons(a.tolist(),f.tolist(),all_triangles=True)
    old=tree(v)
    def outer(y,z):
        p=old.ray_cast(Vector((-65,y,z)),Vector((1,0,0)),40)[0]
        return p.x if p is not None else np.nan
    w,report=ac.model(v,f,outer)
    new=tree(w)
    for role in ('lateral','superior','base'):
        for r in (0,1,2,2.8,3.3,3.8,4.4):
            for theta in np.linspace(0,2*np.pi,32,endpoint=False):
                a,b=r*np.cos(theta),r*np.sin(theta)
                if role=='lateral':p,d=(-65,-.5+a,35.5+b),(1,0,0)
                elif role=='superior':p,d=(-44.5+a,-7.5+b,60),(0,0,-1)
                else:p,d=(-49+a,b,18),(0,0,1)
                h=old.ray_cast(Vector(p),Vector(d),60)[0];k=new.ray_cast(Vector(p),Vector(d),60)[0]
                if h is None or k is None or (h-k).length>.005:raise ValueError('Control AC fallido: '+role)
    for y in np.linspace(-3.5,3.5,41):
        for z in np.linspace(42,47.5,45):
            p=Vector((-28,y,z));d=Vector((-1,0,0))
            h=old.ray_cast(p,d,60)[0];k=new.ray_cast(p,d,60)[0]
            if h is None or k is None or (h-k).length>.005:raise ValueError('Cambio interior AC')
    center=(original.min(0)+original.max(0))/2
    red=bpy.data.materials.new('Revision AC | rojo comun')
    red.diffuse_color=(.55,.045,.065,1);red.use_nodes=True
    bs=red.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value=red.diffuse_color;bs.inputs['Roughness'].default_value=.42
    meshes=[]
    # Only two mesh data blocks, linked across views. Original coordinates are
    # translated by a common center for display; the source file is not modified.
    for label,a,faces in [('REFERENCIA ORIGINAL R13.04S',original,of),('CANDIDATA R13.04AC',w,f)]:
        me=bpy.data.meshes.new(label)
        me.from_pydata((a-center).tolist(),[],faces.tolist());me.update()
        me.materials.append(red)
        for poly in me.polygons:poly.use_smooth=True
        meshes.append((label,me))
    scenes=[]
    for view,direction in [('Frente',(-1,0,0)),('Tres_cuartos',(-1,-.65,.25)),('Interior',(1,0,.75)),('Base',(0,0,-1))]:
        scene=bpy.data.scenes.new('REVISION_AC_'+view)
        scene.unit_settings.system='METRIC';scene.unit_settings.scale_length=.001
        scene.render.engine='BLENDER_EEVEE';scene.render.resolution_x=1600;scene.render.resolution_y=900;scene.render.resolution_percentage=100
        scene.world=bpy.data.worlds.new(scene.name+'_World');scene.world.use_nodes=True
        bg=scene.world.node_tree.nodes.get('Background');bg.inputs[0].default_value=(.12,.12,.12,1);bg.inputs[1].default_value=.6
        forward=Vector(direction).normalized()
        # Specify a stable up vector for the underside view too.
        rot=(-forward).to_track_quat('-Z','Y')
        right=rot@Vector((1,0,0));up=rot@Vector((0,1,0))
        for i,(label,me) in enumerate(meshes):
            offset=right*(-22 if i==0 else 22)
            ob=bpy.data.objects.new(label,me);scene.collection.objects.link(ob);ob.location=offset
            ob['assembly_center_mm']=center.tolist();ob['display_offset_mm']=list(offset)
            ob['role']='IMMUTABLE ORIGINAL SOURCE' if i==0 else 'AC VISUAL CANDIDATE - NOT APPROVED'
            if i==0:
                ob['source_sha256']=ORIGINAL_SHA;ob.hide_select=True
                ob.lock_location=(True,)*3;ob.lock_rotation=(True,)*3;ob.lock_scale=(True,)*3
            cu=bpy.data.curves.new(label,'FONT');cu.body=label;cu.align_x='CENTER';cu.size=1.65
            lbl=bpy.data.objects.new(label+'_rotulo',cu);scene.collection.objects.link(lbl)
            lbl.location=offset-up*19+forward*2;lbl.rotation_euler=rot.to_euler();lbl.hide_select=True
        cd=bpy.data.cameras.new(scene.name+'_Camera')
        cam=bpy.data.objects.new(scene.name+'_Camera',cd);scene.collection.objects.link(cam)
        cam.location=forward*115;cam.rotation_euler=rot.to_euler();cd.type='ORTHO';cd.ortho_scale=94;cd.clip_end=500;scene.camera=cam
        for name,pos,energy,size in [('Key',forward*40+up*35-right*25,120000,45),('Fill',forward*35+right*35,65000,38),('Rim',-forward*20+up*25,85000,30)]:
            ld=bpy.data.lights.new(name,'AREA');ld.energy=energy;ld.shape='DISK';ld.size=size
            obj=bpy.data.objects.new(name,ld);scene.collection.objects.link(obj)
            obj.location=pos;obj.rotation_euler=(-obj.location).to_track_quat('-Z','Y').to_euler()
        scene['status']='Auditoria visual; original S fijo; AC sin aprobar; no es una nueva revision geometrica'
        scene['ac_report_json']=json.dumps(report);scenes.append(scene)
    if bpy.context.window:
        bpy.context.window.scene=scenes[0]
        for area in bpy.context.screen.areas:
            if area.type=='VIEW_3D':
                area.spaces.active.region_3d.view_perspective='CAMERA'
                area.spaces.active.overlay.show_overlays=False
    print('REVISION AC: original S fijo a la izquierda en cada camara; candidato AC a la derecha. Usar selector de escenas y F12.')
if __name__=='__main__':main()
