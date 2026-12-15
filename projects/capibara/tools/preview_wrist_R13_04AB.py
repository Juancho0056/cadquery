"""R13.04AB: rebuild the upper inner panel of AA, with no inward growth.
Open in Blender Scripting and Alt+P. Uses the existing locally generated AA NPZ.
Creates independent AA/AB comparison scenes; never modifies the master or AA.
"""
from pathlib import Path
import hashlib,io,json
import numpy as np

def smooth(t):
    t=np.clip(t,0,1);return t*t*(3-2*t)
def win(t,a,b,c,d):
    return smooth((t-a)/(b-a))*smooth((d-t)/(d-c))

def fit_panel(v,f,rows):
    rows=np.asarray(rows,dtype=float)
    if rows.shape!=(2501,3) or not np.isfinite(rows).all():raise ValueError('Expected 2501 valid panel samples')
    D=np.c_[np.ones(len(rows)),rows[:,1],rows[:,2]-45.5]
    coef=np.linalg.lstsq(D,rows[:,0],rcond=None)[0]
    res=rows[:,0]-D@coef
    if not (-51.4<coef[0]<-50.9 and abs(coef[1])<.1 and .1<coef[2]<.25 and .01<np.std(res)<.12):raise ValueError('Unexpected AA inner panel geometry')
    x,y,z=v.T
    plane=coef[0]+coef[1]*y+coef[2]*(z-45.5)+np.quantile(res,.02)
    mask=win(y,-5.6,-4.5,4.5,5.6)*win(z,42.7,43.5,48.1,49.)*win(x,-52.5,-51.9,-50.,-49.6)
    d=np.minimum(np.maximum(x-plane,0),.40)*mask
    w=v.copy();w[:,0]-=d
    changed=np.any(w!=v,axis=1)
    if not changed.any() or d.max()>.25 or np.any(w[:,0]>v[:,0]) or not np.array_equal(w[:,1:],v[:,1:]):raise ValueError('Invalid panel displacement')
    if np.any(changed&((z<=42.7)|(z>=49.)|(x<=-52.5)|(x>=-49.6)|(np.abs(y)>5.6))):raise ValueError('Modified a protected region')
    affected=np.any(changed[f],axis=1);a=v[f[affected]];b=w[f[affected]]
    n0=np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0]);n1=np.cross(b[:,1]-b[:,0],b[:,2]-b[:,0])
    if np.any(np.einsum('ij,ij->i',n0,n1)<=0):raise ValueError('Unexpected face rotation')
    return w,coef,dict(moved_vertices=int(changed.sum()),affected_faces=int(affected.sum()),max_displacement_mm=float(d.max()),plane_coefficients=coef.tolist(),before_std_mm=float(np.std(res)))

def main():
    import bpy
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    text=bpy.context.space_data.text if bpy.context.space_data and bpy.context.space_data.type=='TEXT_EDITOR' else None
    script=Path(bpy.path.abspath(text.filepath)).resolve() if text and text.filepath else Path(__file__).resolve()
    folder=script.parent.parent/'generated'/'R13_04AA'
    if not (folder/'manifest.json').exists():raise RuntimeError('Missing AA: run build_wrist_R13_04AA.py in system Python once.')
    manifest=json.loads((folder/'manifest.json').read_text(encoding='utf-8'))
    if manifest['revision']!='R13.04AA' or manifest['source_left_sha256']!='a843b4bfac3bbfacc8c0b0cfb9a21494ba19e0fb1a4356eb0b90aefb14de38e0':raise ValueError('Wrong AA manifest')
    raw=(folder/'forearm_L_candidate.npz').read_bytes()
    if hashlib.sha256(raw).hexdigest()!=manifest['asset_sha256']:raise ValueError('AA asset hash mismatch')
    with np.load(io.BytesIO(raw),allow_pickle=False) as q:v,f=q['vertices'],q['faces']
    if v.shape!=(manifest['vertices'],3) or f.shape!=(manifest['faces'],3) or f.min()<0 or f.max()>=len(v) or not np.isfinite(v).all():raise ValueError('Invalid AA mesh')
    def sample(a):
        tree=BVHTree.FromPolygons(a.tolist(),f.tolist(),all_triangles=True)
        inner=[];outer=[]
        for y in np.linspace(-4.5,4.5,61):
            for z in np.linspace(43.3,48.2,41):
                i=tree.ray_cast(Vector((-28,y,z)),Vector((-1,0,0)),37)[0]
                o=tree.ray_cast(Vector((-65,y,z)),Vector((1,0,0)),37)[0]
                if i is None or o is None:raise ValueError('Missing reference ray')
                inner.append((i.x,y,z));outer.append(o.x)
        return np.asarray(inner),np.asarray(outer)
    before,obefore=sample(v);w,coef,report=fit_panel(v,f,before);after,oafter=sample(w)
    r=after[:,0]-(coef[0]+coef[1]*after[:,1]+coef[2]*(after[:,2]-45.5))
    report.update(after_std_mm=float(np.std(r)),outer_max_change_mm=float(np.max(np.abs(oafter-obefore))),min_directional_span_mm=float(np.min(after[:,0]-oafter)))
    if report['outer_max_change_mm']>.002 or report['min_directional_span_mm']<6. or report['after_std_mm']>.4*report['before_std_mm']:raise ValueError('AA/AB panel check failed: '+str(report))
    # Comparison only, no write to any existing geometry.
    red=bpy.data.materials.new('R13_04AB_Rojo');red.diffuse_color=(.55,.045,.065,1);red.use_nodes=True
    bs=red.node_tree.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=red.diffuse_color;bs.inputs['Roughness'].default_value=.42
    scenes=[]
    for side,sign in [('L',1),('R',-1)]:
        a=v*[sign,1,1];b=w*[sign,1,1];faces=f if sign==1 else f[:,[0,2,1]]
        center=(a.min(0)+a.max(0))/2
        for view,direction in [('Interior',(sign,0,1)),('Panel_interno',(sign,0,.15)),('Exterior',(-sign,0,0)),('Base',(0,0,-1))]:
            scene=bpy.data.scenes.new(f'R13_04AB_{side}_{view}')
            scene.unit_settings.system='METRIC';scene.unit_settings.scale_length=.001
            scene.render.engine='BLENDER_EEVEE'
            scene.render.resolution_x=1400;scene.render.resolution_y=850;scene.render.resolution_percentage=100
            scene.world=bpy.data.worlds.new(scene.name+'_World');scene.world.use_nodes=True
            scene.world.node_tree.nodes.get('Background').inputs[0].default_value=(.12,.12,.12,1)
            scene.world.node_tree.nodes.get('Background').inputs[1].default_value=.6
            forward=Vector(direction).normalized();rotation=(-forward).to_track_quat('-Z','Y')
            right=rotation@Vector((1,0,0));up=rotation@Vector((0,1,0))
            for label,verts,offset in [('Anterior R13.04AA',a,-right*19),('Panel R13.04AB',b,right*19)]:
                me=bpy.data.meshes.new(label);me.from_pydata((verts-center).tolist(),[],faces.tolist());me.update()
                obj=bpy.data.objects.new(label,me);scene.collection.objects.link(obj);obj.location=offset
                obj['assembly_center_mm']=center.tolist();obj['comparison_offset_mm']=list(offset);obj['status']='Visual only'
                me.materials.append(red)
                for poly in me.polygons:poly.use_smooth=True
                cu=bpy.data.curves.new(label,'FONT');cu.body=label;cu.align_x='CENTER';cu.size=2.05
                obj=bpy.data.objects.new(label+'_rotulo',cu);scene.collection.objects.link(obj);obj.location=offset-up*19+forward*2;obj.rotation_euler=rotation.to_euler()
            cd=bpy.data.cameras.new(scene.name+'_Camera');cam=bpy.data.objects.new(scene.name+'_Camera',cd);scene.collection.objects.link(cam)
            cam.location=forward*115;cam.rotation_euler=rotation.to_euler();cd.type='ORTHO';cd.ortho_scale=82;cd.clip_end=500;scene.camera=cam
            for name,pos,energy,size in [('Key',forward*40+up*35-right*25,120000,45),('Fill',forward*35+right*35,65000,38),('Rim',-forward*20+up*25,85000,30)]:
                ld=bpy.data.lights.new(name,'AREA');ld.energy=energy;ld.shape='DISK';ld.size=size
                obj=bpy.data.objects.new(name,ld);scene.collection.objects.link(obj);obj.location=pos;obj.rotation_euler=(-obj.location).to_track_quat('-Z','Y').to_euler()
            scene['status']='AA/AB comparison; not approved for printing';scene['panel_report_json']=json.dumps(report);scenes.append(scene)
    if bpy.context.window:
        bpy.context.window.scene=scenes[1]
        for area in bpy.context.screen.areas:
            if area.type=='VIEW_3D':
                area.spaces.active.region_3d.view_perspective='CAMERA';area.spaces.active.overlay.show_overlays=False
    print('R13.04AB: eight independent scenes; AA and original master unchanged. '+json.dumps(report))
if __name__=='__main__':main()
