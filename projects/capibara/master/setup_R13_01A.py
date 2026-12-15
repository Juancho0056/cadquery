"""R13.01A rebuilt chest. Native editable mesh + independent Boolean tools.
No dependencies beyond Blender's bundled numpy. Coordinates in assembly mm.
"""
from pathlib import Path
import bpy, numpy as np, json, hashlib, bmesh
from mathutils import Matrix,Vector

def install(folder,objects,armroot,main,root):
    doc=json.loads((folder/'R13_01A_Report.json').read_text(encoding='utf-8'))
    path=folder/'R13_01A_Pechera.npz'
    if hashlib.sha256(path.read_bytes()).hexdigest()!=doc['geometry_sha256']:
        raise ValueError('R13.01A: hash de pechera incorrecto')
    with np.load(path,allow_pickle=False) as d:
        v=d['vertices'];f=d['faces']
    if len(v)!=doc['mesh']['vertices'] or len(f)!=doc['mesh']['triangles'] or not np.isfinite(v).all():
        raise ValueError('R13.01A: geometria invalida')
    old=next(o for o in objects if o['id_original']=='P03_01')
    col=bpy.data.collections.new('R13_01A_Pechera_reconstruida');main.children.link(col)
    refs=bpy.data.collections.new('R13_01A_Referencia_pechera_R12C20A');main.children.link(refs)
    center=(v.min(axis=0)+v.max(axis=0))/2
    mesh=bpy.data.meshes.new('R13_01A_Carcasa_regular_y_relieve');mesh.from_pydata((v-center).tolist(),[],f.tolist());mesh.update()
    ob=bpy.data.objects.new('Armor_Chest_R13_01A',mesh);col.objects.link(ob);ob.parent=armroot;ob.matrix_parent_inverse=Matrix.Identity(4);ob.location=Vector(center.tolist())
    ob['id_original']='P03_01';ob['revision']='R13.01A';ob['status']='CANDIDATA: carcasa reconstruida, sin autorizacion de impresion'
    ob['shell_axial_min_target_mm']=2.0;ob['magnet_diameter_mm']=6.0;ob['magnet_thickness_mm']=2.7
    ob['nominal_magnet_gap_mm']=2.2;ob['source']='Silueta original P03_01; cuerpo R12C18; relieve reconstruido; pose neutra'
    mesh.materials.append(old.data.materials[0]);ob.color=old.color
    # Smooth curved sheets; keep the rim flat. Mark the shell-to-rim transition sharp.
    sheet=int(doc['mesh']['triangles_per_sheet']);n=int(doc['mesh']['vertices']//2)
    for p in mesh.polygons:p.use_smooth=p.index<2*sheet
    # Preserve previous geometry (including original Basis and adaptation Shape Key).
    for c in list(old.users_collection):c.objects.unlink(old)
    refs.objects.link(old);old.name='Armor_Chest_R12C20A_REFERENCIA';old.hide_render=True;old.hide_set(True);refs.hide_render=True;refs.hide_viewport=True
    bpy.context.view_layer.update()
    src=folder/'magnet_chest_R13_01A.py';ns={'__name__':'r13_seats','__file__':str(src)};exec(compile(src.read_bytes(),str(src),'exec'),ns)
    result=ns['build']([ob],armroot,main,{'chest_proposed_seats':doc['seats']})
    root['R13_01A_seat_validation']=result['status'];root['assembly_revision']='R13_01A';root['assembly_status']='R13.01A carcasa nueva; verificar booleanas y laminado; NO imprimir produccion'
    main.name='Capibara_R13_01A_Editable';ob['R13_01A_seat_validation']=result['status']
    bpy.data.texts.new('R13_01A_Report.json').write(json.dumps(doc,indent=2,ensure_ascii=False))
    for sel in bpy.context.selected_objects:sel.select_set(False)
    ob.select_set(True);bpy.context.view_layer.objects.active=ob
    bpy.context.view_layer.update();return ob
