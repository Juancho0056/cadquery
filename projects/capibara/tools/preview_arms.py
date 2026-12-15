"""Blender candidate preview: eight active arm objects, seven persisted meshes.
Run in a separate empty scene. Does not alter the historical master.
blender -b --python preview_arms.py -- /path/to/arms /path/to/preview.blend
"""
import bpy, sys, json, hashlib
from pathlib import Path
import numpy as np
from mathutils import Matrix

def preview(folder, dest):
    if bpy.data.filepath or any(o.type=='MESH' and o.name!='Cube' for o in bpy.data.objects):
        raise RuntimeError('Use a fresh Blender scene')
    if dest.exists():raise FileExistsError(dest)
    manifest=json.loads((folder/'arm_manifest.json').read_text(encoding='utf-8'))
    if manifest['revision']!='R13.04S' or len(manifest['parts'])!=8 or len(manifest['assets'])!=7:
        raise ValueError('Unexpected arm manifest')
    ids={r['id_original'] for r in manifest['parts']}
    if ids!={f'P06_{i:02d}' for i in range(1,9)}:raise ValueError('Unexpected identifiers')
    for name,r in manifest['assets'].items():
        if Path(name).name!=name:raise ValueError('Invalid asset name')
        if hashlib.sha256((folder/name).read_bytes()).hexdigest()!=r['sha256']:raise ValueError('Asset hash mismatch: '+name)
    prepared=[]
    for r in manifest['parts']:
        with np.load(folder/r['asset'],allow_pickle=False) as a:v=a['vertices'].astype(float);f=a['faces'].astype(np.int32)
        p=np.asarray(r['pivot_mm'])
        if r['space']=='assembly_reflected':
            if r['reflect_x']:v[:,0]*=-1;f=f[:,[0,2,1]]
            v-=p
        elif r['space']!='local':raise ValueError('Unknown coordinates')
        if v.shape!=(r['vertices'],3) or f.shape!=(r['faces'],3) or not np.isfinite(v).all():raise ValueError('Invalid mesh')
        prepared.append((r,v,f))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    scene.unit_settings.system='METRIC';scene.unit_settings.scale_length=0.001
    col=bpy.data.collections.new('R13_04S_ARM_CANDIDATE');scene.collection.children.link(col)
    root=bpy.data.objects.new('ARM_ASSEMBLY_MM',None);col.objects.link(root)
    mats={}
    for role,color in [('red',(.65,.10,.12,1)),('gold',(.76,.48,.12,1))]:
        mat=bpy.data.materials.new(role);mat.diffuse_color=color;mats[role]=mat
    for r,v,f in prepared:
        name=r['role']+'_'+r['side']
        mesh=bpy.data.meshes.new(name);mesh.from_pydata(v.tolist(),[],f.tolist());mesh.update()
        if mesh.validate(verbose=False):raise ValueError('Blender modified invalid mesh: '+name)
        ob=bpy.data.objects.new(name,mesh);col.objects.link(ob);ob.parent=root;ob.matrix_parent_inverse=Matrix.Identity(4);ob.location=r['pivot_mm']
        ob['id_original']=r['id_original'];ob['status']='Static candidate; not approved for printing';ob['source_asset']=r['asset']
        if r['magnetic_reference']:ob['magnetic_reference_json']=json.dumps(r['magnetic_reference'])
        mesh.materials.append(mats['gold' if r['role']=='Union' else 'red'])
        for poly in mesh.polygons:poly.use_smooth=True
    bpy.context.view_layer.update()
    assert len([ob for ob in col.objects if ob.type=='MESH'])==8
    bpy.ops.wm.save_as_mainfile(filepath=str(dest.resolve()),compress=True)

if __name__=='__main__':
    folder,dest=map(Path,sys.argv[sys.argv.index('--')+1:])
    preview(folder,dest)
