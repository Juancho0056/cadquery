"""R13.04Z: additive wrist panels, separate Blender comparisons.
Run from Scripting > Open > Alt+P. Original R13.04S remains untouched.
The boolean union is validated at runtime; no print export.
"""
from pathlib import Path
import hashlib, io
import numpy as np
import bpy, bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

MASTER_DIR=None
SOURCES={'L':('R13_04R_Antebrazo_L.npz','a843b4bfac3bbfacc8c0b0cfb9a21494ba19e0fb1a4356eb0b90aefb14de38e0'),'R':('R13_04S_Antebrazo_R.npz','a6d3f50c2caa5eaa9cca8b93bb2dcd38a642661a6e35e383f68ed5b6151802a8')}

def load(folder,side):
    name,expected=SOURCES[side];raw=(folder/name).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=expected:raise ValueError('Wrong original NPZ; git lfs pull')
    with np.load(io.BytesIO(raw),allow_pickle=False) as a:return a['vertices'],a['faces']

def smooth(t):
    t=np.clip(t,0,1);return t*t*(3-2*t)
def win(t,a,b,c,d):return smooth((t-a)/(b-a))*smooth((d-t)/(d-c))

def patch(role):
    if role=='outer':ar=np.linspace(-5.4,4.6,69);br=np.linspace(40.25,49.6,64)
    elif role=='inner':ar=np.linspace(-49.1,-44.7,35);br=np.linspace(-2.1,2.1,35)
    else:raise ValueError(role)
    a,b=np.meshgrid(ar,br,indexing='ij');a=a.ravel();b=b.ravel()
    if role=='outer':
        weight=win(a,-5.4,-4.1,3.3,4.6)*win(b,40.25,41.1,48.6,49.6)
        target=59.1-.12*(b-42);base=np.full(len(a),55.5);s=base+.12+weight*(target-base-.12)
        top=np.c_[-s,a,b];bot=np.c_[-base,a,b]
    else:
        weight=win(a,-49.1,-48.5,-45.3,-44.7)*win(b,-2.1,-1.5,1.5,2.1)
        target=31.45-.28*(a+47);base=np.full(len(a),28.65);s=base+.12+weight*(target-base-.12)
        top=np.c_[a,b,s];bot=np.c_[a,b,base]
    n=len(top);na=len(ar);nb=len(br);fs=[]
    for i in range(na-1):
        for j in range(nb-1):
            k=i*nb+j;l=k+nb;fs.extend([[k,l,l+1],[k,l+1,k+1]])
    face=np.array(fs)
    edge=np.r_[np.arange(nb),np.arange(1,na)*nb+nb-1,np.arange((na-1)*nb+nb-2,(na-1)*nb-1,-1),np.arange(na-2,0,-1)*nb]
    side=[]
    for i,j in zip(edge,np.roll(edge,-1)):side.extend([[i,j,j+n],[i,j+n,i+n]])
    vv=np.vstack([top,bot]);ff=np.vstack([face,face[:,::-1]+n,side])
    if role=='outer':ff=ff[:,::-1]
    return vv,ff

def make(scene,name,v,f):
    me=bpy.data.meshes.new(name);me.from_pydata(v.tolist(),[],f.tolist());me.update()
    ob=bpy.data.objects.new(name,me);scene.collection.objects.link(ob);return ob

def topology(me):
    bm=bmesh.new();bm.from_mesh(me)
    try:
        if not bm.faces:raise ValueError('Empty mesh')
        bad=sum(not e.is_manifold or not e.is_contiguous for e in bm.edges)
        bad_v=sum(not v.is_manifold for v in bm.verts)
        # Count connected vertex components.
        seen=set();components=0
        for v in bm.verts:
            if v in seen:continue
            components+=1;stack=[v];seen.add(v)
            while stack:
                for e in stack.pop().link_edges:
                    for u in e.verts:
                        if u not in seen:seen.add(u);stack.append(u)
        return bad,bad_v,components,bm.calc_volume(signed=True)
    finally:bm.free()

def tree(me):
    return BVHTree.FromPolygons([v.co.copy() for v in me.vertices],[tuple(p.vertices) for p in me.polygons],all_triangles=False)
def seat_test(a,b):
    # Compare first intersections on both nominal magnetic seat disks.
    for role in ('lateral','upper'):
        for r in (0.,1.,2.,2.8):
            for angle in np.linspace(0,2*np.pi,16,endpoint=False):
                u=r*np.cos(angle);v=r*np.sin(angle)
                p,d=((-65,-.5+u,35.5+v),(1,0,0)) if role=='lateral' else ((-44.5+u,-7.5+v,60),(0,0,-1))
                x=a.ray_cast(Vector(p),Vector(d),50)[0];y=b.ray_cast(Vector(p),Vector(d),50)[0]
                if (x is None)!=(y is None) or (x is not None and (x-y).length>.015):raise ValueError('Magnet first-hit changed: '+role)

def main():
    text=bpy.context.space_data.text if bpy.context.space_data and bpy.context.space_data.type=='TEXT_EDITOR' else None
    path=Path(bpy.path.abspath(text.filepath)).resolve() if text and text.filepath else Path(__file__).resolve()
    folder=Path(MASTER_DIR) if MASTER_DIR else path.parent.parent/'master'
    v,f=load(folder,'L');rv,rf=load(folder,'R')
    if not np.array_equal(v*[-1,1,1],rv) or not np.array_equal(f[:,[0,2,1]],rf):raise ValueError('Mirror mismatch')
    window=bpy.context.window
    if window is None:raise RuntimeError('Run in Blender interactive window')
    prior=window.scene
    work=bpy.data.scenes.new('R13_04Z_Boolean_Work');window.scene=work
    original=make(work,'R13_04Z_Original_Reference',v,f)
    candidate=make(work,'R13_04Z_Union_Result',v,f)
    old=topology(original.data)
    try:
        for role in ('outer','inner'):
            pv,pf=patch(role);operand=make(work,'R13_04Z_Operand_'+role,pv,pf)
            check=topology(operand.data)
            if check[:3]!=(0,0,1) or check[3]<=0:raise ValueError('Invalid additive solid')
            bpy.context.view_layer.objects.active=candidate
            candidate.select_set(True)
            mod=candidate.modifiers.new('R13_04Z_'+role,'BOOLEAN');mod.operation='UNION';mod.solver='EXACT';mod.object=operand
            bpy.ops.object.modifier_apply(modifier=mod.name)
            bpy.data.objects.remove(operand,do_unlink=True)
            now=topology(candidate.data)
            if now[:3]!=(0,0,1) or now[3]<=old[3]:raise ValueError('Union not a closed single solid: '+str(now))
        seat_test(tree(original.data),tree(candidate.data))
        cv=np.array([tuple(x.co) for x in candidate.data.vertices],dtype=float)
        cf=[tuple(p.vertices) for p in candidate.data.polygons]
    except Exception:
        window.scene=prior
        work['status']='FAILED: boolean or magnetic gate; not an approved candidate'
        raise
    red=bpy.data.materials.new('R13_04Z_Rojo');red.diffuse_color=(.52,.045,.065,1);red.use_nodes=True
    bs=red.node_tree.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=red.diffuse_color;bs.inputs['Roughness'].default_value=.43
    scenes=[]
    for side,sign in [('L',1),('R',-1)]:
        src=v*[sign,1,1];new=cv*[sign,1,1]
        sourcefaces=f.tolist() if sign==1 else f[:,::-1].tolist()
        newfaces=cf if sign==1 else [p[::-1] for p in cf]
        for view,d in [('Exterior',(-sign,0,0)),('Interior',(sign,0,1)),('Lateral',(0,-1,.35))]:
            scene=bpy.data.scenes.new(f'R13_04Z_{side}_{view}')
            scene.unit_settings.system='METRIC';scene.unit_settings.scale_length=.001
            scene.render.engine='BLENDER_EEVEE';scene.render.resolution_x=1400;scene.render.resolution_y=850;scene.render.resolution_percentage=100
            scene.world=bpy.data.worlds.new(scene.name+'_World');scene.world.use_nodes=True
            scene.world.node_tree.nodes.get('Background').inputs[0].default_value=(.12,.12,.12,1)
            scene.world.node_tree.nodes.get('Background').inputs[1].default_value=.6
            forward=Vector(d).normalized();rotation=(-forward).to_track_quat('-Z','Y');right=rotation@Vector((1,0,0));up=rotation@Vector((0,1,0))
            center=(src.min(0)+src.max(0))/2
            for label,verts,faces,offset in [('Original R13.04S',src,sourcefaces,-right*19),('Candidato R13.04Z',new,newfaces,right*19)]:
                me=bpy.data.meshes.new(label);me.from_pydata((verts-center).tolist(),[],faces);me.update()
                ob=bpy.data.objects.new(label,me);scene.collection.objects.link(ob);ob.location=offset;me.materials.append(red)
                for poly in me.polygons:poly.use_smooth=True
                cu=bpy.data.curves.new(label,'FONT');cu.body=label;cu.align_x='CENTER';cu.size=2.05
                ob=bpy.data.objects.new(label+'_rotulo',cu);scene.collection.objects.link(ob);ob.location=offset-up*19+forward*2;ob.rotation_euler=rotation.to_euler()
            cd=bpy.data.cameras.new(scene.name+'_Camera');cam=bpy.data.objects.new(scene.name+'_Camera',cd);scene.collection.objects.link(cam)
            cam.location=forward*115;cam.rotation_euler=rotation.to_euler();cd.type='ORTHO';cd.ortho_scale=82;cd.clip_end=500;scene.camera=cam
            for name,pos,energy,size in [('Key',forward*40+up*35-right*25,120000,45),('Fill',forward*35+right*35,65000,38),('Rim',-forward*20+up*25,85000,30)]:
                ld=bpy.data.lights.new(name,'AREA');ld.energy=energy;ld.shape='DISK';ld.size=size
                ob=bpy.data.objects.new(name,ld);scene.collection.objects.link(ob);ob.location=pos;ob.rotation_euler=(-ob.location).to_track_quat('-Z','Y').to_euler()
            scene['status']='Visual comparison only; not print approved';scenes.append(scene)
    window.scene=scenes[0]
    bpy.data.scenes.remove(work)
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            area.spaces.active.region_3d.view_perspective='CAMERA'
            area.spaces.active.overlay.show_overlays=False
    print('R13.04Z: comparison scenes created; boolean closedness and sampled seats passed. Original preserved.')
if __name__=='__main__':main()
