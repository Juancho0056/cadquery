"""R13.04Y wrist comparison; run in Blender Scripting > Open > Run Script.
Creates separate comparison scenes, never replaces the existing assembly.
Requires the hydrated master NPZ files; only NumPy and Blender are needed.
"""
from pathlib import Path
import hashlib, io, numpy as np

SOURCES={
 'L':('R13_04R_Antebrazo_L.npz','a843b4bfac3bbfacc8c0b0cfb9a21494ba19e0fb1a4356eb0b90aefb14de38e0'),
 'R':('R13_04S_Antebrazo_R.npz','a6d3f50c2caa5eaa9cca8b93bb2dcd38a642661a6e35e383f68ed5b6151802a8')}
# Optionally set this to the directory containing the original extracted NPZs.
MASTER_DIR=None

def load(folder,side):
    name,expected=SOURCES[side];p=folder/name
    raw=p.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=expected:
        raise ValueError(f'Source mismatch: {p}. Run git lfs pull; verify original revision.')
    with np.load(io.BytesIO(raw),allow_pickle=False) as a:return a['vertices'],a['faces']

def smooth(t):
    t=np.clip(t,0,1);return t*t*(3-2*t)

def win(t,a,b,c,d):
    return smooth((t-a)/(b-a))*smooth((d-t)/(d-c))

def candidate(v,f):
    x,y,z=v.T
    # Outer lateral skin: -X on left, opposite on mirrored right.
    r=np.hypot(y+.5,z-35.5)
    mask=win(y,-6,-4.3,3.9,5.7)*win(z,39.4,40.2,47.7,50.3)*smooth((-x-54)/1.3)*smooth((r-4.55)/.40)
    target=-58.25+.12*(z-42)
    dx=np.maximum(0,x-target)*mask*.95
    # Close the obsolete inner depression, up to a locally fitted rim plane.
    # Do not move lower face or the remaining magnetic seats.
    rr=np.hypot(x+46.85,(y+.1)*.93)
    wt=smooth((3.35-rr)/.9)*win(z,28.65,29.1,31.7,33.2)
    zt=31.45-.28*(x+47)
    dz=np.maximum(0,zt-z)*wt*.985
    w=v.copy();w[:,0]-=dx;w[:,2]+=dz
    changed=np.any(v!=w,axis=1)
    protected=((r<=4.55)&(x<-54))|((np.hypot(x+44.5,y+7.5)<=4.8)&(z>33))|(z<=28.65)
    if np.any(changed&protected):raise ValueError('Protected region changed')
    if not np.isfinite(w).all() or np.any(w[:,0]>v[:,0]) or np.any(w[:,2]<v[:,2]):raise ValueError('Invalid displacement')
    return w

def create_comparison(folder):
    import bpy
    from mathutils import Vector
    vl,fl=load(folder,'L');vr,fr=load(folder,'R')
    if not np.array_equal(vl*[-1,1,1],vr) or not np.array_equal(fl[:,[0,2,1]],fr):raise ValueError('Mirror mismatch')
    w=candidate(vl,fl)
    # Separate scenes: original working scene is retained.
    previous=bpy.context.window.scene if bpy.context.window else None
    red=bpy.data.materials.new('R13_04Y_Comparacion_Rojo')
    red.diffuse_color=(.52,.045,.065,1);red.use_nodes=True
    bs=red.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value=red.diffuse_color;bs.inputs['Roughness'].default_value=.43
    scenes=[]
    for side,v,f,new in [('L',vl,fl,w),('R',vr,fr,w*[-1,1,1])]:
        # Use separate scenes per view so labels always face the relevant camera.
        for view,direction in [('Exterior',(-1,0,0) if side=='L' else (1,0,0)),('Interior',(1,0,1) if side=='L' else (-1,0,1))]:
            scene=bpy.data.scenes.new(f'R13_04Y_{side}_{view}')
            scene.unit_settings.system='METRIC';scene.unit_settings.scale_length=.001
            scene.render.engine='BLENDER_EEVEE'
            scene.render.resolution_x=1200;scene.render.resolution_y=700;scene.render.resolution_percentage=100
            scene.world=bpy.data.worlds.new(scene.name+'_World')
            scene.world.use_nodes=True
            scene.world.node_tree.nodes.get('Background').inputs[0].default_value=(.12,.12,.12,1)
            scene.world.node_tree.nodes.get('Background').inputs[1].default_value=.6
            center=(v.min(0)+v.max(0))/2
            forward=Vector(direction).normalized()
            rotation=(-forward).to_track_quat('-Z','Y')
            right=rotation@Vector((1,0,0));up=rotation@Vector((0,1,0))
            def add_mesh(name,verts,offset):
                # Centering is display only; true source pivot and translation documented.
                me=bpy.data.meshes.new(name);me.from_pydata((verts-center).tolist(),[],f.tolist());me.update()
                ob=bpy.data.objects.new(name,me);scene.collection.objects.link(ob)
                ob.location=offset;ob['assembly_center_mm']=center.tolist()
                ob['comparison_offset_mm']=list(offset);ob['status']='Visual comparison only; no production approval'
                me.materials.append(red)
                for poly in me.polygons:poly.use_smooth=True
            for label,verts,offset in [('Original_R13_04S',v,-right*17),('Muñeca_Candidata_R13_04Y',new,right*17)]:
                add_mesh(label+'_'+side,verts,offset)
                cu=bpy.data.curves.new(label,'FONT');cu.body=label.replace('_',' ');cu.align_x='CENTER';cu.size=2.05
                ob=bpy.data.objects.new(label+'_rotulo',cu);scene.collection.objects.link(ob)
                ob.location=offset-up*19+forward*2;ob.rotation_euler=rotation.to_euler()
            camdata=bpy.data.cameras.new(scene.name+'_Camera');cam=bpy.data.objects.new(scene.name+'_Camera',camdata);scene.collection.objects.link(cam)
            cam.location=forward*115;cam.rotation_euler=rotation.to_euler();camdata.type='ORTHO';camdata.ortho_scale=75;camdata.clip_end=500
            scene.camera=cam
            for name,pos,energy,size in [('Key',forward*40+up*35-right*25,120000,45),('Fill',forward*35+right*35,65000,38),('Rim',-forward*20+up*25,85000,30)]:
                ld=bpy.data.lights.new(name,'AREA');ld.energy=energy;ld.shape='DISK';ld.size=size
                ob=bpy.data.objects.new(name,ld);scene.collection.objects.link(ob);ob.location=pos
                ob.rotation_euler=(-ob.location).to_track_quat('-Z','Y').to_euler()
            scene['revision']='R13.04Y comparison; original preserved; not print approved'
            scenes.append(scene)
    if bpy.context.window:
        bpy.context.window.scene=scenes[0]
        for area in bpy.context.screen.areas:
            if area.type=='VIEW_3D':area.spaces.active.region_3d.view_perspective='CAMERA'
    print('R13.04Y: four comparison scenes created; original assembly retained.')
    return scenes

def main():
    import bpy
    text=bpy.context.space_data.text if bpy.context.space_data and bpy.context.space_data.type=='TEXT_EDITOR' else None
    script=Path(bpy.path.abspath(text.filepath)).resolve() if text and text.filepath else Path(__file__).resolve()
    folder=Path(MASTER_DIR) if MASTER_DIR else script.parent.parent/'master'
    create_comparison(folder)

if __name__=='__main__':main()
