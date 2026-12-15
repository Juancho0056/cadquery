"""R13.04AC: hard-surface exterior with a fixed AA comparison.
Open this file in Blender Scripting and Alt+P. No new dependencies.
Uses the existing generated R13_04AA geometry; never overwrites it.
"""
from pathlib import Path
import hashlib, io, json
import numpy as np

def smooth(t):
    t=np.clip(t,0,1);return t*t*(3-2*t)
def win(t,a,b,c,d):return smooth((t-a)/(b-a))*smooth((d-t)/(d-c))

def model(v,f,outer_hit):
    x,y,z=v.T;r=np.hypot(y+.5,z-35.5);u=np.abs(y+.35)
    roi=(x<-52.5)&(r>4.65)&(z>29.8)&(z<50.15)&(u<10.8)
    ys=np.linspace(-12,12,121);zs=np.linspace(28,51,116)
    a=np.array([[outer_hit(float(yy),float(zz)) for yy in ys] for zz in zs]);valid=np.isfinite(a)
    gy,gz=np.meshgrid(ys,zs);mask=valid&(np.hypot(gy+.5,gz-35.5)>4.62)
    s=np.where(mask,-a,0.);den=mask.astype(float)
    for _ in range(3):
        for axis in (0,1):
            s=(np.roll(s,1,axis)+2*s+np.roll(s,-1,axis))/4;den=(np.roll(den,1,axis)+2*den+np.roll(den,-1,axis))/4
    a=s/np.maximum(den,1e-12)
    ids=np.flatnonzero(roi);xx=x[ids];yy=y[ids];zz=z[ids];rr=r[ids];uu=u[ids]
    yi=(yy-ys[0])/(ys[1]-ys[0]);zi=(zz-zs[0])/(zs[1]-zs[0]);j=yi.astype(int);i=zi.astype(int);p=yi-j;q=zi-i
    def interp(a):return (1-q)*((1-p)*a[i,j]+p*a[i,j+1])+q*((1-p)*a[i+1,j]+p*a[i+1,j+1])
    s=interp(a);coverage=interp(den)
    # Broad inclined plane with two defined side bevels and a separate ring shoulder.
    central=58.27-.075*(zz-42)
    b=uu-4.5;side=central-1.22*np.where(b<=-.25,0.,np.where(b>=.25,b,(b+.25)**2))
    shoulder=58.446-.44*smooth((rr-4.65)/.95)
    target=shoulder+(side-shoulder)*smooth((rr-5.55)/1.25)
    weight=win(zz,29.8,33.0,48.6,50.15)*smooth((10.8-uu)/1.8)*smooth((rr-4.65)/.55)*smooth((coverage-.25)/.45)
    depth=xx+s
    weight*=smooth((1.5-np.maximum(depth,0))/1.25)*smooth((-xx-52.5)/1.0)
    delta=np.zeros(len(v));delta[ids]=-.90*np.clip(target-s,-.60,.85)*weight
    # Preserve the two tiny inherited triangles by smoothly fading the local deformation.
    local=np.minimum(np.hypot(y+6.15,z-35.60),np.hypot(y+6.30,z-36.36))
    delta*=smooth((local-.24)/.85)
    w=v.copy();w[:,0]+=delta
    n0=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]);n1=np.cross(w[f[:,1]]-w[f[:,0]],w[f[:,2]]-w[f[:,0]])
    affected=np.any((delta!=0)[f],axis=1);dot=np.einsum('ij,ij->i',n0,n1);bad=affected&(dot<=0)
    if not np.array_equal(w[~roi],v[~roi]):raise ValueError('Protected vertex changed')
    if not np.isfinite(w).all() or np.linalg.norm(n1,axis=1).min()<=0 or bad.any():raise ValueError('Exterior face gate failed: '+str(int(bad.sum())))
    return w,dict(moved=int(np.sum(delta!=0)),max_outward=float(-delta.min()),max_reduction=float(delta.max()),affected_faces=int(affected.sum()),nonpositive_normal_dot=int(bad.sum()),area_min=float(np.linalg.norm(n1,axis=1).min()/2))

def main():
    import bpy
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    text=bpy.context.space_data.text if bpy.context.space_data and bpy.context.space_data.type=='TEXT_EDITOR' else None
    script=Path(bpy.path.abspath(text.filepath)).resolve() if text and text.filepath else Path(__file__).resolve()
    folder=script.parent.parent/'generated'/'R13_04AA'
    if not (folder/'manifest.json').exists():raise RuntimeError('Falta AA; ejecutar build_wrist_R13_04AA.py en Python del sistema una sola vez.')
    manifest=json.loads((folder/'manifest.json').read_text(encoding='utf-8'))
    if manifest['revision']!='R13.04AA' or manifest['source_left_sha256']!='a843b4bfac3bbfacc8c0b0cfb9a21494ba19e0fb1a4356eb0b90aefb14de38e0':raise ValueError('Wrong AA manifest')
    raw=(folder/'forearm_L_candidate.npz').read_bytes()
    if hashlib.sha256(raw).hexdigest()!=manifest['asset_sha256']:raise ValueError('AA hash mismatch')
    with np.load(io.BytesIO(raw),allow_pickle=False) as a:v,f=a['vertices'],a['faces']
    if v.shape!=(manifest['vertices'],3) or f.shape!=(manifest['faces'],3) or not np.isfinite(v).all() or f.min()<0 or f.max()>=len(v):raise ValueError('Invalid AA data')
    def tree(a):return BVHTree.FromPolygons(a.tolist(),f.tolist(),all_triangles=True)
    old=tree(v)
    def outer(y,z):
        p=old.ray_cast(Vector((-65,y,z)),Vector((1,0,0)),40)[0]
        return p.x if p is not None else np.nan
    w,report=model(v,f,outer);new=tree(w)
    # The original seat face and the mating surfaces are not part of the deformation.
    for role in ('lateral','superior','base'):
        for radius in (0,1,2,2.8,3.3,3.8,4.4):
            for theta in np.linspace(0,2*np.pi,32,endpoint=False):
                a,b=radius*np.cos(theta),radius*np.sin(theta)
                if role=='lateral':p,d=(-65,-.5+a,35.5+b),(1,0,0)
                elif role=='superior':p,d=(-44.5+a,-7.5+b,60),(0,0,-1)
                else:p,d=(-49+a,b,18),(0,0,1)
                x=old.ray_cast(Vector(p),Vector(d),60)[0];y=new.ray_cast(Vector(p),Vector(d),60)[0]
                if x is None or y is None or (x-y).length>.005:raise ValueError('Protected first-hit gate failed: '+role)
    for y in np.linspace(-3.5,3.5,41):
        for z in np.linspace(42,47.5,45):
            p=Vector((-28,y,z));d=Vector((-1,0,0))
            a=old.ray_cast(p,d,60)[0];b=new.ray_cast(p,d,60)[0]
            if a is None or b is None or (a-b).length>.005:raise ValueError('Inner panel changed')
    # One scene, one fixed reference, one independent candidate; both the same left-side wrist.
    scene=bpy.data.scenes.new('R13_04AC_Comparacion')
    scene.unit_settings.system='METRIC';scene.unit_settings.scale_length=.001
    scene.render.engine='BLENDER_EEVEE';scene.render.resolution_x=1400;scene.render.resolution_y=850;scene.render.resolution_percentage=100
    scene.world=bpy.data.worlds.new(scene.name+'_World');scene.world.use_nodes=True
    bg=scene.world.node_tree.nodes.get('Background');bg.inputs[0].default_value=(.12,.12,.12,1);bg.inputs[1].default_value=.6
    red=bpy.data.materials.new('R13_04AC_Rojo');red.diffuse_color=(.55,.045,.065,1);red.use_nodes=True
    bs=red.node_tree.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=red.diffuse_color;bs.inputs['Roughness'].default_value=.42
    center=(v.min(0)+v.max(0))/2
    forward=Vector((-1,0,0));rot=(-forward).to_track_quat('-Z','Y');right=rot@Vector((1,0,0));up=rot@Vector((0,1,0))
    for label,a,offset in [('Referencia fija R13.04AA',v,-right*19),('Candidata R13.04AC',w,right*19)]:
        me=bpy.data.meshes.new(label);me.from_pydata((a-center).tolist(),[],f.tolist());me.update()
        obj=bpy.data.objects.new(label,me);scene.collection.objects.link(obj);obj.location=offset
        obj['assembly_center_mm']=center.tolist();obj['comparison_offset_mm']=list(offset);obj['status']='Visual only; not print approved'
        me.materials.append(red)
        for poly in me.polygons:poly.use_smooth=True
        cu=bpy.data.curves.new(label,'FONT');cu.body=label;cu.align_x='CENTER';cu.size=2.0
        obj=bpy.data.objects.new(label+'_rotulo',cu);scene.collection.objects.link(obj)
        obj.location=offset-up*19+forward*2;obj.rotation_euler=rot.to_euler()
    cd=bpy.data.cameras.new(scene.name+'_Camera');cam=bpy.data.objects.new(scene.name+'_Camera',cd);scene.collection.objects.link(cam)
    cam.location=forward*115;cam.rotation_euler=rot.to_euler();cd.type='ORTHO';cd.ortho_scale=82;cd.clip_end=500;scene.camera=cam
    for name,pos,energy,size in [('Key',forward*40+up*35-right*25,120000,45),('Fill',forward*35+right*35,65000,38),('Rim',-forward*20+up*25,85000,30)]:
        ld=bpy.data.lights.new(name,'AREA');ld.energy=energy;ld.shape='DISK';ld.size=size
        obj=bpy.data.objects.new(name,ld);scene.collection.objects.link(obj);obj.location=pos;obj.rotation_euler=(-obj.location).to_track_quat('-Z','Y').to_euler()
    scene['status']='Fixed AA reference, AC exterior only; visual comparison';scene['report_json']=json.dumps(report)
    if bpy.context.window:
        bpy.context.window.scene=scene
        for area in bpy.context.screen.areas:
            if area.type=='VIEW_3D':
                area.spaces.active.region_3d.view_perspective='CAMERA';area.spaces.active.overlay.show_overlays=False
    print('R13.04AC: referencia AA intacta, candidata AC independiente. '+json.dumps(report))
if __name__=='__main__':main()
