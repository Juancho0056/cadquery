"""Blender background scene builder for CAD54 assembled arm inspection."""
import bpy,sys,math
from pathlib import Path
from mathutils import Vector
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
folder=Path(args[0]).resolve() if args else Path(__file__).resolve().parent.parent/'generated/CAD54'
bpy.ops.wm.read_factory_settings(use_empty=True)
for name,file in [('CAD54_Armadura','candidate_armor.glb'),('CAD54_Ensamblado','candidate_assembled.glb'),('CAD52_Referencia','prior_CAD52_armor.glb'),('CAD12_Estable','baseline_armor.glb')]:
    scene=bpy.data.scenes.new(name)
    bpy.context.window.scene=scene
    bpy.ops.import_scene.gltf(filepath=str(folder/file))
    meshes=[o for o in scene.objects if o.type=='MESH']
    armor=[o for o in meshes if not any(k in o.name.lower() for k in ('body','hand'))]
    pts=[o.matrix_world@Vector(p) for o in armor for p in o.bound_box]
    center=sum(pts,Vector())/len(pts)
    extent=max((p-center).length for p in pts)
    for label,direction in [('Exterior',(-1,-1,.45)),('Interior',(1,1,.35)),('Lateral',(0,-1,.1)),('Superior',(0,0,1))]:
        data=bpy.data.cameras.new(name+'_'+label);cam=bpy.data.objects.new(data.name,data);scene.collection.objects.link(cam)
        cam.location=center+Vector(direction).normalized()*extent*4
        cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler()
        data.type='ORTHO';data.ortho_scale=extent*2.5;data.clip_end=10000
        if label=='Interior':scene.camera=cam
    scene.unit_settings.system='METRIC';scene.unit_settings.scale_length=.001
    scene.render.engine='BLENDER_WORKBENCH'
    scene.display.shading.color_type='MATERIAL'
    scene.display.shading.light='STUDIO'
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':
                sp=area.spaces.active;sp.region_3d.view_location=center;sp.region_3d.view_distance=extent*3
                sp.region_3d.view_rotation=scene.camera.rotation_euler.to_quaternion()
                sp.clip_end=10000;sp.shading.color_type='MATERIAL'
bpy.context.window.scene=bpy.data.scenes['CAD54_Armadura']
bpy.ops.wm.save_as_mainfile(filepath=str(folder/'Brazo_CAD54_revision.blend'))
