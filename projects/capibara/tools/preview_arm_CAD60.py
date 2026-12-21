"""CAD60 comparison workspace: frozen CAD54 and independent working copy."""
import bpy,sys
from pathlib import Path
from mathutils import Vector
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
project=Path(__file__).resolve().parent.parent
src=Path(args[0]).resolve() if args else project/'generated/CAD54/candidate_armor.glb'
out=project/'generated/CAD60'
out.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.name='CAD60_Comparacion'
def load(name,path):
    col=bpy.data.collections.new(name);scene.collection.children.link(col)
    before=set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(path))
    objs=set(bpy.data.objects)-before
    for o in objs:
        for old in list(o.users_collection):old.objects.unlink(o)
        col.objects.link(o)
    return col,objs
ref,ro=load('01_CAD54_REFERENCIA_FIJA',src)
candidate=out/'candidate_armor.glb'
if not candidate.exists():raise FileNotFoundError('CAD60 candidate did not pass validation')
work,wo=load('02_CAD60_EN_RECONSTRUCCION',candidate)
def bounds(objs):
    pts=[o.matrix_world@Vector(p) for o in objs if o.type=='MESH' for p in o.bound_box]
    return [min(p[i] for p in pts) for i in range(3)],[max(p[i] for p in pts) for i in range(3)]
lo,hi=bounds(ro)
# glTF import converts Y-up to Blender Z-up. Separate along Blender X.
gap=max(hi[i]-lo[i] for i in range(3))*.35
width=hi[0]-lo[0]
for objs,shift in [(ro,-width-gap),(wo,0)]:
    for o in objs:
        if o.parent not in objs:o.location.x+=shift
        if objs is ro:
            o.lock_location=(True,)*3;o.lock_rotation=(True,)*3;o.lock_scale=(True,)*3
            o.hide_select=True
ref.hide_select=True
bpy.context.view_layer.update()
lo,hi=bounds(ro|wo);center=Vector([(a+b)/2 for a,b in zip(lo,hi)])
extent=max(b-a for a,b in zip(lo,hi))
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            sp=area.spaces.active
            sp.shading.color_type='VERTEX'
            sp.region_3d.view_location=center
            sp.region_3d.view_distance=extent*1.7
            sp.region_3d.view_rotation=Vector((1,0,0)).to_track_quat('Z','Y')
            sp.region_3d.view_perspective='ORTHO'
            sp.clip_end=10000
            sp.overlay.show_floor=False
scene['reference']='CAD54 frozen; CAD60 initially identical unless candidate GLB exists'
dest=out/'Brazo_CAD60_comparacion.blend'
if dest.exists():raise FileExistsError(str(dest))
bpy.ops.wm.save_as_mainfile(filepath=str(dest))
