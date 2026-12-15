"""AE: flat nonfunctional underside, fixed original S comparison. Reuses generated AD."""
from pathlib import Path
import hashlib,io,json
import numpy as np


def smooth(t):
    t=np.clip(t,0,1);return t*t*(3-2*t)
def win(t,a,b,c,d):return smooth((t-a)/(b-a))*smooth((d-t)/(d-c))

def model(v,f,hit):
    x,y,z=v.T;delta=np.zeros(len(v));rows=[]
    for side in (-1,1):
        samples=np.array([(xx,yy*side,hit(xx,yy*side)) for xx in np.linspace(-52.5,-42.5,101) for yy in np.linspace(6.8,8.6,19)])
        if not np.isfinite(samples).all():raise ValueError('Missing bottom sample')
        D=np.c_[np.ones(len(samples)),samples[:,0]+49,samples[:,1]]
        co=np.linalg.lstsq(D,samples[:,2],rcond=None)[0];res=samples[:,2]-D@co
        plane=co[0]+co[1]*(x+49)+co[2]*y;target=plane+np.quantile(res,.99)
        if not (28.5<co[0]<29 and -.20<co[1]<-.15 and abs(co[2])<.02):raise ValueError('Unexpected plane')
        circle=smooth((np.hypot(x+49,y)-5.85)/.65)
        rect=smooth(np.hypot(np.maximum(np.abs(x+44)-3.6,0),np.maximum(np.abs(y)-3.8,0))/.75)
        mask=win(x,-55.8,-54.6,-39.3,-38.0)*win(side*y,-.1,.1,9.6,10.9)*smooth((.30-np.abs(z-plane))/.17)*circle*rect
        d=np.clip(target-z,0,.18)*mask;delta+=d
        rows.append(dict(side=side,coeff=co.tolist(),std_before=float(np.std(res)),max_delta=float(d.max())))
    w=v.copy();w[:,2]+=delta
    changed=np.any(w!=v,axis=1)
    affected=np.any(changed[f],axis=1);a=v[f[affected]];b=w[f[affected]]
    n=np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0]);nn=np.cross(b[:,1]-b[:,0],b[:,2]-b[:,0]);bad=np.einsum('ij,ij->i',n,nn)<=0
    if bad.any() or delta.max()>.181 or np.any(delta<0):raise ValueError('Face rotation or displacement gate')
    protected=(np.hypot(x+49,y)<=5.85)|((np.abs(x+44)<=3.6)&(np.abs(y)<=3.8))
    if np.any(changed&protected) or not np.array_equal(w[:,:2],v[:,:2]):raise ValueError('Functional connector moved')
    return w,dict(moved=int(changed.sum()),affected=int(affected.sum()),max_mm=float(delta.max()),planes=rows)

def refine(v,f):
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    def tree(a):return BVHTree.FromPolygons(a.tolist(),f.tolist(),all_triangles=True)
    old=tree(v)
    def hit(t,p,d):
        a=t.ray_cast(Vector(p),Vector(d),60)[0]
        return np.asarray(a) if a is not None else None
    def bottom(x,y):
        h=hit(old,(x,y,18),(0,0,1))
        return float(h[2]) if h is not None else np.nan
    w,r=model(v,f,bottom);new=tree(w)
    for role in ('lateral','superior','base'):
        for radius in (0,1,2,2.8,3.3,3.8,4.4):
            for theta in np.linspace(0,2*np.pi,32,endpoint=False):
                a,b=radius*np.cos(theta),radius*np.sin(theta)
                p,d=((-65,-.5+a,35.5+b),(1,0,0)) if role=='lateral' else (((-44.5+a,-7.5+b,60),(0,0,-1)) if role=='superior' else ((-49+a,b,18),(0,0,1)))
                h,k=hit(old,p,d),hit(new,p,d)
                if (h is None)!=(k is None) or (h is not None and np.linalg.norm(h-k)>.005):raise ValueError('Protected first hit changed: '+role)
    for row in r['planes']:
        side=row['side'];points=[];spans=[]
        for x in np.linspace(-52.5,-42.5,101):
            for y in np.linspace(6.8,8.6,19)*side:
                a,b=hit(old,(x,y,60),(0,0,-1)),hit(new,(x,y,60),(0,0,-1))
                c=hit(new,(x,y,18),(0,0,1))
                if a is None or b is None or c is None or np.linalg.norm(a-b)>.005:raise ValueError('Upper surface changed')
                points.append((x,y,c[2]));spans.append(b[2]-c[2])
        p=np.array(points);D=np.c_[np.ones(len(p)),p[:,0]+49,p[:,1]]
        row['std_after']=float(np.std(p[:,2]-D@row['coeff']))
        row['min_directional_span_mm']=float(min(spans))
        if row['std_after']>.2*row['std_before'] or min(spans)<5.0:raise ValueError('Bottom plane quality gate failed')
    return w,r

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
    w,report=refine(w,g)
    center=(v.min(0)+v.max(0))/2
    red=bpy.data.materials.new('AE common red');red.diffuse_color=(.55,.045,.065,1);red.use_nodes=True
    bs=red.node_tree.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=red.diffuse_color;bs.inputs['Roughness'].default_value=.42
    meshes=[]
    for label,a,b in [('REFERENCIA ORIGINAL R13.04S',v,f),('CANDIDATA R13.04AE',w,g)]:
        me=bpy.data.meshes.new(label);me.from_pydata((a-center).tolist(),[],b.tolist());me.update()
        me.materials.append(red)
        for p in me.polygons:p.use_smooth=True
        meshes.append((label,me))
    scenes=[]
    for view,d in [('Frente',(-1,0,0)),('Tres_cuartos',(-1,-.65,.3)),('Interior',(1,0,.75)),('Base',(0,0,-1)),('Base_oblicua',(-1,-.5,-.6))]:
        scene=bpy.data.scenes.new('R13_04AE_'+view);scene.unit_settings.system='METRIC';scene.unit_settings.scale_length=.001
        scene.render.engine='BLENDER_EEVEE';scene.render.resolution_x=1600;scene.render.resolution_y=900;scene.render.resolution_percentage=100
        scene.world=bpy.data.worlds.new(scene.name+'_World');scene.world.use_nodes=True
        bg=scene.world.node_tree.nodes.get('Background');bg.inputs[0].default_value=(.12,.12,.12,1);bg.inputs[1].default_value=.6
        forward=Vector(d).normalized();rot=(-forward).to_track_quat('-Z','Y');right=rot@Vector((1,0,0));up=rot@Vector((0,1,0))
        for i,(label,me) in enumerate(meshes):
            offset=right*(-22 if i==0 else 22)
            ob=bpy.data.objects.new(label,me);scene.collection.objects.link(ob);ob.location=offset
            ob['assembly_center_mm']=center.tolist();ob['display_offset_mm']=list(offset)
            ob['status']='Reference S' if i==0 else 'Visual candidate AE, not print approved'
            if i==0:ob.hide_select=True;ob.lock_location=(True,)*3;ob.lock_rotation=(True,)*3;ob.lock_scale=(True,)*3
            cu=bpy.data.curves.new(label,'FONT');cu.body=label;cu.align_x='CENTER';cu.size=1.65
            lbl=bpy.data.objects.new(label+'_rotulo',cu);scene.collection.objects.link(lbl);lbl.location=offset-up*19+forward*2;lbl.rotation_euler=rot.to_euler();lbl.hide_select=True
        cd=bpy.data.cameras.new(scene.name+'_Camera');cam=bpy.data.objects.new(scene.name+'_Camera',cd);scene.collection.objects.link(cam)
        cam.location=forward*115;cam.rotation_euler=rot.to_euler();cd.type='ORTHO';cd.ortho_scale=94;cd.clip_end=500;scene.camera=cam
        for name,pos,energy,size in [('Key',forward*40+up*35-right*25,120000,45),('Fill',forward*35+right*35,65000,38),('Rim',-forward*20+up*25,85000,30)]:
            ld=bpy.data.lights.new(name,'AREA');ld.energy=energy;ld.shape='DISK';ld.size=size
            ob=bpy.data.objects.new(name,ld);scene.collection.objects.link(ob);ob.location=pos;ob.rotation_euler=(-ob.location).to_track_quat('-Z','Y').to_euler()
        scene['status']='Original S fixed; AE underside refinement; visual only';scene['ae_report_json']=json.dumps(report);scenes.append(scene)
    if bpy.context.window:
        bpy.context.window.scene=scenes[3]
        for area in bpy.context.screen.areas:
            if area.type=='VIEW_3D':
                area.spaces.active.region_3d.view_perspective='CAMERA';area.spaces.active.overlay.show_overlays=False
    print('AE: S fixed left, AE right in every camera; original retained. '+json.dumps(report))
if __name__=='__main__':main()
