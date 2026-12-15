"""Recovery of original exterior: load one indexed mesh with integrated local magnet cavities."""
import bpy, numpy as np, json, hashlib, math
from mathutils import Matrix, Vector

def install(folder,objects,armroot,main,root):
    doc=json.loads((folder/'R13_02D_Report.json').read_text(encoding='utf-8'))
    path=folder/'R13_02D_Pechera.npz'
    if hashlib.sha256(path.read_bytes()).hexdigest()!=doc['geometry_sha256']:
        raise ValueError('R13.02D: hash incorrecto')
    with np.load(path,allow_pickle=False) as d:v=d['vertices'];f=d['faces']
    if len(v)!=doc['mesh']['vertices'] or len(f)!=doc['mesh']['triangles'] or not np.isfinite(v).all():
        raise ValueError('R13.02D: geometria invalida')
    old=next(o for o in objects if o.get('id_original')=='P03_01')
    col=bpy.data.collections.new('R13_02D_Pechera_recuperada');main.children.link(col)
    refs=bpy.data.collections.new('R13_02D_Referencias_ocultas');main.children.link(refs)
    def make(name,v,f,col):
        center=(v.min(axis=0)+v.max(axis=0))/2
        mesh=bpy.data.meshes.new(name+'_mesh');mesh.from_pydata((v-center).tolist(),[],f.tolist());mesh.update()
        ob=bpy.data.objects.new(name,mesh);col.objects.link(ob);ob.parent=armroot;ob.matrix_parent_inverse=Matrix.Identity(4);ob.location=Vector(center.tolist())
        if old.data.materials:mesh.materials.append(old.data.materials[0])
        ob.color=old.color
        for face in mesh.polygons:face.use_smooth=True
        if hasattr(mesh,'set_sharp_from_angle'):mesh.set_sharp_from_angle(angle=math.radians(25))
        else:
            edge_normals={}
            for face in mesh.polygons:
                for key in face.edge_keys:edge_normals.setdefault(tuple(sorted(key)),[]).append(face.normal.copy())
            for edge in mesh.edges:
                ns=edge_normals.get(tuple(sorted(edge.vertices)),[])
                if len(ns)==2:edge.use_edge_sharp=ns[0].dot(ns[1])<math.cos(math.radians(25))
        return ob
    ob=make('Armor_Chest_R13_02D',v,f,col)
    ob['id_original']='P03_01';ob['revision']='R13.02D';ob['status']='Retopologia localizada cara hexagono; chaflanes pendientes; NO imprimir produccion'
    ob['magnet_diameter_mm']=6.;ob['magnet_thickness_mm']=2.7;ob['nominal_magnet_gap_mm']=2.2
    ob['magnet_seats_status']='INTEGRADOS; FONDOS VERIFICADOS; CRUCES EXTERIORES HEREDADOS PENDIENTES'
    ob['print_tilt_x_candidate_deg']=30.;ob['print_support_status']='No cortar silueta; validar brim o apoyo temporal en laminador'
    for row in doc['seats']:
        n=np.asarray(row['normal']);u=np.array([1.,0.,0.]);u-=n*np.dot(u,n);u/=np.linalg.norm(u);rot=np.column_stack([u,np.cross(n,u),n]);q=(v-np.asarray(row['center']))@rot
        idx=np.flatnonzero((np.linalg.norm(q[:,:2],axis=1)<3.76)&(q[:,2]>row['mouth_mm']-.005)&(q[:,2]<row['floor_mm']+.005))
        group=ob.vertex_groups.new(name='Alojamiento_'+row['name'])
        if len(idx):group.add(idx.tolist(),1.,'REPLACE')
    # Optional display-only analytic corner normals; base mesh remains unchanged.
    with np.load(folder/'R13_02D_Normales.npz',allow_pickle=False) as d:
        normals=d['loops']
    if len(normals)==len(ob.data.loops) and hasattr(ob.data,'normals_split_custom_set'):
        ob.data.normals_split_custom_set(normals.tolist())
    with np.load(folder/'R13_02D_Grupos.npz',allow_pickle=False) as d:
        for name in d.files:
            group=ob.vertex_groups.new(name=name)
            if len(d[name]):group.add(d[name].tolist(),1.,'REPLACE')
    with np.load(folder/'R13_02B_Pechera.npz',allow_pickle=False) as d:
        ref=make('Armor_Chest_R13_02B_REFERENCIA',d['vertices'],d['faces'],refs);ref.hide_render=True;ref.hide_set(True)
    with np.load(folder/'R13_02A_Pechera.npz',allow_pickle=False) as d:
        ref=make('Armor_Chest_R13_02A_REFERENCIA',d['vertices'],d['faces'],refs);ref.hide_render=True;ref.hide_set(True)
    with np.load(folder/'R13_02A_Fuente.npz',allow_pickle=False) as d:
        ref=make('P03_01_ORIGINAL_misma_pose',d['original_shifted'],d['faces'],refs);ref.hide_render=True;ref.hide_set(True)
    with np.load(folder/'R13_01H_Pechera.npz',allow_pickle=False) as d:
        ref=make('Armor_Chest_R13_01H_REFERENCIA',d['vertices'],d['faces'],refs);ref.hide_render=True;ref.hide_set(True)
    for c in list(old.users_collection):c.objects.unlink(old)
    refs.objects.link(old);old.name='Armor_Chest_R12C20A_REFERENCIA';old.hide_render=True;old.hide_set(True)
    refs.hide_render=True;refs.hide_viewport=True
    root['R13_02D_seat_validation']='LOCAL_PATCH_FLOORS_OK_INHERITED_EXTRA_CROSSINGS';root['assembly_revision']='R13_02D';root['assembly_status']='Exterior original recuperado; validar impresion y ajuste interno; NO imprimir produccion'
    main.name='Capibara_R13_02D_Editable'
    for file in ('R13_02D_Report.json','LEEME_R13_02D.md'):
        bpy.data.texts.new(file).write((folder/file).read_text(encoding='utf-8'))
    for sel in bpy.context.selected_objects:sel.select_set(False)
    ob.select_set(True);bpy.context.view_layer.objects.active=ob;bpy.context.view_layer.update()
    return ob
