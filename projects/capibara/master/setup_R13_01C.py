"""R13.01C rebuilt chest. Native editable mesh + independent Boolean tools.
No dependencies beyond Blender's bundled numpy. Coordinates in assembly mm.
"""
from pathlib import Path
import bpy, numpy as np, json, hashlib, bmesh
from mathutils import Matrix,Vector

def install(folder,objects,armroot,main,root):
    doc=json.loads((folder/'R13_01C_Report.json').read_text(encoding='utf-8'))
    path=folder/'R13_01C_Pechera.npz'
    if hashlib.sha256(path.read_bytes()).hexdigest()!=doc['geometry_sha256']:
        raise ValueError('R13.01C: hash de pechera incorrecto')
    with np.load(path,allow_pickle=False) as d:
        v=d['vertices'];f=d['faces']
    if len(v)!=doc['mesh']['vertices'] or len(f)!=doc['mesh']['triangles'] or not np.isfinite(v).all():
        raise ValueError('R13.01C: geometria invalida')
    old=next(o for o in objects if o['id_original']=='P03_01')
    col=bpy.data.collections.new('R13_01C_Pechera_reconstruida');main.children.link(col)
    refs=bpy.data.collections.new('R13_01C_Referencia_pechera_R12C20A');main.children.link(refs)
    center=(v.min(axis=0)+v.max(axis=0))/2
    mesh=bpy.data.meshes.new('R13_01C_Carcasa_regular_y_relieve');mesh.from_pydata((v-center).tolist(),[],f.tolist());mesh.update()
    ob=bpy.data.objects.new('Armor_Chest_R13_01C',mesh);col.objects.link(ob);ob.parent=armroot;ob.matrix_parent_inverse=Matrix.Identity(4);ob.location=Vector(center.tolist())
    ob['id_original']='P03_01';ob['revision']='R13.01C';ob['status']='CANDIDATA: carcasa reconstruida, sin autorizacion de impresion'
    ob['shell_axial_min_target_mm']=2.0;ob['magnet_diameter_mm']=6.0;ob['magnet_thickness_mm']=2.7
    ob['nominal_magnet_gap_mm']=2.2;ob['source']='Interior R13.01B remuestreado y desplazado 0.08 mm hacia fuera; perimetro redondeado y relieves con triangulacion alineada a contornos'
    mesh.materials.append(old.data.materials[0]);ob.color=old.color
    # Smooth curved sheets; keep the rim flat. Mark the shell-to-rim transition sharp.
    sheet=int(doc['mesh']['triangles_per_sheet']);n=int(doc['mesh']['vertices']//2)
    for p in mesh.polygons:p.use_smooth=p.index<2*sheet
    # Keep mechanical transitions sharp; do not smooth over the rim or panel bevels.
    import math
    if hasattr(mesh, 'set_sharp_from_angle'):
        mesh.set_sharp_from_angle(angle=math.radians(28))
    else:
        edge_normals={}
        for face in mesh.polygons:
            for key in face.edge_keys:edge_normals.setdefault(tuple(sorted(key)),[]).append(face.normal.copy())
        for edge in mesh.edges:
            ns=edge_normals.get(tuple(sorted(edge.vertices)),[])
            if len(ns)==2:edge.use_edge_sharp=ns[0].dot(ns[1])<math.cos(math.radians(28))
    # Groups are editing aids on the integrated solid; no disconnected panel parts.
    params=json.loads((folder/'R13_01C_Exterior.json').read_text(encoding='utf-8'))
    def group(name,indices):
        g=ob.vertex_groups.new(name=name)
        if len(indices):g.add(np.asarray(indices,dtype=int).tolist(),1.0,'REPLACE')
    group('Interior_Ajuste_cuerpo',np.arange(n,2*n));group('Exterior_Carcasa',np.arange(n))
    x=v[:n,0];z=v[:n,2]
    for name,panel in zip(('Hexagono_central','Panel_izquierdo','Panel_derecho','Placa_inferior','Banda_intermedia'),params['panels']):
        poly=np.asarray(panel['contour']);inside=np.zeros(n,dtype=bool)
        for i in range(len(poly)):
            a,b=poly[i],poly[(i+1)%len(poly)]
            if abs(b[1]-a[1])>1e-12:inside^=((a[1]>z)!=(b[1]>z))&(x<(b[0]-a[0])*(z-a[1])/(b[1]-a[1])+a[0])
        group(name,np.flatnonzero(inside))
    bpy.data.texts.new('R13_01C_Exterior.json').write(json.dumps(params,indent=2))
    bpy.data.texts.new('R13_01C_Perimetro.json').write((folder/'R13_01C_Perimetro.json').read_text(encoding='utf-8'))
    # Preserve previous geometry (including original Basis and adaptation Shape Key).
    for c in list(old.users_collection):c.objects.unlink(old)
    refs.objects.link(old);old.name='Armor_Chest_R12C20A_REFERENCIA';old.hide_render=True;old.hide_set(True);refs.hide_render=True;refs.hide_viewport=True
    bpy.context.view_layer.update()
    src=folder/'magnet_chest_R13_01C.py';ns={'__name__':'r13_seats','__file__':str(src)};exec(compile(src.read_bytes(),str(src),'exec'),ns)
    result=ns['build']([ob],armroot,main,{'chest_proposed_seats':doc['seats']})
    root['R13_01C_seat_validation']=result['status'];root['assembly_revision']='R13_01C';root['assembly_status']='R13.01C carcasa nueva; verificar booleanas y laminado; NO imprimir produccion'
    main.name='Capibara_R13_01C_Editable';ob['R13_01C_seat_validation']=result['status']
    bpy.data.texts.new('R13_01C_Report.json').write(json.dumps(doc,indent=2,ensure_ascii=False))
    for sel in bpy.context.selected_objects:sel.select_set(False)
    ob.select_set(True);bpy.context.view_layer.objects.active=ob
    bpy.context.view_layer.update();return ob
