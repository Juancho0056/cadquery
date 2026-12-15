"""R13.01H: load a single editable solid with integrated magnet seats (no chest Boolean at runtime)."""
import bpy,numpy as np,json,hashlib,math
from mathutils import Matrix,Vector

def install(folder,objects,armroot,main,root):
    doc=json.loads((folder/'R13_01H_Report.json').read_text(encoding='utf-8'))
    path=folder/'R13_01H_Pechera.npz'
    if hashlib.sha256(path.read_bytes()).hexdigest()!=doc['geometry_sha256']:
        raise ValueError('R13.01H: hash incorrecto')
    with np.load(path,allow_pickle=False) as d:v=d['vertices'];f=d['faces']
    if len(v)!=doc['mesh']['vertices'] or len(f)!=doc['mesh']['triangles'] or not np.isfinite(v).all():
        raise ValueError('R13.01H: geometria invalida')
    old=next(o for o in objects if o['id_original']=='P03_01')
    col=bpy.data.collections.new('R13_01H_Pechera_solida');main.children.link(col)
    refs=bpy.data.collections.new('R13_01H_Referencias_ocultas');main.children.link(refs)
    def mesh_object(name,v,f,col):
        center=(v.min(axis=0)+v.max(axis=0))/2
        mesh=bpy.data.meshes.new(name+'_mesh');mesh.from_pydata((v-center).tolist(),[],f.tolist());mesh.update()
        ob=bpy.data.objects.new(name,mesh);col.objects.link(ob);ob.parent=armroot;ob.matrix_parent_inverse=Matrix.Identity(4);ob.location=Vector(center.tolist())
        if old.data.materials:mesh.materials.append(old.data.materials[0])
        ob.color=old.color
        for face in mesh.polygons:face.use_smooth=True
        if hasattr(mesh,'set_sharp_from_angle'):mesh.set_sharp_from_angle(angle=math.radians(28))
        else:
            edge_normals={}
            for face in mesh.polygons:
                for key in face.edge_keys:edge_normals.setdefault(tuple(sorted(key)),[]).append(face.normal.copy())
            for edge in mesh.edges:
                ns=edge_normals.get(tuple(sorted(edge.vertices)),[])
                if len(ns)==2:edge.use_edge_sharp=ns[0].dot(ns[1])<math.cos(math.radians(28))
        return ob
    ob=mesh_object('Armor_Chest_R13_01H',v,f,col)
    ob['id_original']='P03_01';ob['revision']='R13.01H';ob['status']='CANDIDATA: malla unica con alojamientos integrados; NO imprimir produccion'
    ob['magnet_diameter_mm']=6.0;ob['magnet_thickness_mm']=2.7;ob['nominal_magnet_gap_mm']=2.2
    ob['magnet_seats_status']='INTEGRADOS_OFFLINE_VERIFICADOS_POR_RAYOS'
    ob['shell_target_normal_mm']=2.15;ob['rim_target_mm']=2.5
    with np.load(folder/'R13_01H_Grupos.npz',allow_pickle=False) as groups:
        for name in groups.files:
            g=ob.vertex_groups.new(name=name);ids=groups[name].astype(int).tolist()
            if ids:g.add(ids,1.0,'REPLACE')
    support=doc['support'];ob['print_tilt_x_deg']=support['angle'];ob['print_plane_contact_mm2']=support['actual_cap_area_mm2']
    # Flat shading for the exact planar support faces.
    plane=np.asarray(support['normal']); zz=v@plane
    for face in ob.data.polygons:
        if max(abs(zz[i]-support['plane']) for i in face.vertices)<1e-5:face.use_smooth=False
    # The exact mesh already has the reliefs integrated. Analytic per-corner normals
    # are a visual improvement only and are not required for printing.
    with np.load(folder/'R13_01H_Normales.npz',allow_pickle=False) as sh:
        patch=sh['patch']; normals=sh['loops']
        assert len(patch)==len(ob.data.polygons) and len(normals)==len(ob.data.loops)
        edge_faces={}
        for face in ob.data.polygons:
            for key in face.edge_keys:edge_faces.setdefault(tuple(sorted(key)),[]).append(face.index)
        for edge in ob.data.edges:
            ff=edge_faces.get(tuple(sorted(edge.vertices)),[])
            if len(ff)==2 and patch[ff[0]]>=0 and patch[ff[1]]>=0:
                edge.use_edge_sharp=bool(patch[ff[0]]!=patch[ff[1]])
        try:
            ob.data.normals_split_custom_set(normals.tolist())
            ob['analytic_shading']='APPLIED'
        except (AttributeError,RuntimeError,ValueError) as exc:
            ob['analytic_shading']='FALLBACK: '+str(exc)
    design=bpy.data.collections.new('R13_01H_Componentes_editables_NO_IMPRIMIR');main.children.link(design)
    with np.load(folder/'R13_01H_Base.npz',allow_pickle=False) as d:
        base=mesh_object('Carcasa_H_sin_relieve_sin_imanes',d['vertices'],d['faces'],design)
        base['status']='Fuente editable; requiere regeneracion offline para actualizar resultado final'
    with np.load(folder/'R13_01H_Relieves.npz',allow_pickle=False) as d:
        for name in ('Hexagono','Panel_L','Panel_R','Placa_inferior','Banda'):
            comp=mesh_object('H_'+name,d[name+'_v'],d[name+'_f'],design)
            comp['status']='Fuente de relieve; NO imprimir por separado'
    design.hide_render=True;design.hide_viewport=True
    with np.load(folder/'R13_01G_Pechera.npz',allow_pickle=False) as d:
        refg=mesh_object('Armor_Chest_R13_01G_REFERENCIA',d['vertices'],d['faces'],refs)
        refg.hide_render=True;refg.hide_set(True)
    with np.load(folder/'R13_01D_Pechera.npz',allow_pickle=False) as d:
        refd=mesh_object('Armor_Chest_R13_01D_REFERENCIA',d['vertices'],d['faces'],refs)
        refd.hide_render=True;refd.hide_set(True)
    with np.load(folder/'R13_01E_Pechera.npz',allow_pickle=False) as d:
        refe=mesh_object('Armor_Chest_R13_01E_REFERENCIA',d['vertices'],d['faces'],refs)
        refe.hide_render=True;refe.hide_set(True)
    with np.load(folder/'R13_01F_Pechera.npz',allow_pickle=False) as d:
        reff=mesh_object('Armor_Chest_R13_01F_REFERENCIA',d['vertices'],d['faces'],refs)
        reff.hide_render=True;reff.hide_set(True)
    # Keep C and legacy sources available.
    with np.load(folder/'R13_01C_Pechera.npz',allow_pickle=False) as d:
        ref=mesh_object('Armor_Chest_R13_01C_REFERENCIA',d['vertices'],d['faces'],refs)
    ref.hide_render=True;ref.hide_set(True)
    for c in list(old.users_collection):c.objects.unlink(old)
    refs.objects.link(old);old.name='Armor_Chest_R12C20A_REFERENCIA';old.hide_render=True;old.hide_set(True)
    refs.hide_render=True;refs.hide_viewport=True
    root['R13_01H_seat_validation']='INTEGRATED_OFFLINE_PASS_SAMPLED';root['assembly_revision']='R13_01H';root['assembly_status']='R13.01H pechera solida integrada; validar Blender y laminado; NO imprimir produccion'
    main.name='Capibara_R13_01H_Editable'
    for file in ('R13_01H_Report.json','R13_01H_Parameters.json','R13_01H_Support.json'):
        bpy.data.texts.new(file).write((folder/file).read_text(encoding='utf-8'))
    for sel in bpy.context.selected_objects:sel.select_set(False)
    ob.select_set(True);bpy.context.view_layer.objects.active=ob;bpy.context.view_layer.update()
    return ob
