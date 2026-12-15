"""R12C.21B — editable armor master, experimental thin chest seats. Blender 4.1+/5.x; new scene."""
from pathlib import Path
import json, hashlib
import numpy as np
import bpy
from mathutils import Vector, Matrix


USE_EXACT_USER_POSES = False  # True: reproducir el reacomodo exacto de Untitled.stl
USE_R12C19E_POSES = False  # True: recuperar la posicion anterior
USE_R12C19F_POSES = False  # True: volver a la espalda anterior sin soportes
ENABLE_REAR_SEATS = True  # Booleanas editables, se retiran si falla la validacion
ENABLE_R12C19H_PARTS = True  # False: conjunto G sin los cuatro candidatos nuevos
USE_SIDE_HINGES = False  # True: variante de anclaje lateral de las dos aletas
USE_R12C19H_ARM_POSES = False  # True: conservar las posiciones originales H de brazos
ENABLE_R12C19I_BOOTS = True  # False: recuperar conjunto H1 sin botas
ENABLE_R12C19J_HEAD = True  # False: recuperar conjunto I sin casco y mascara
ENABLE_R12C19J5_DISCS = True  # False: volver al casco J4 sin discos laterales
ENABLE_R12C19J4_HELMET = True  # False: casco J2 sin ajuste de borde J4
ENABLE_R12C19J3_MASK = True  # False: mascara J2
ENABLE_R12C19J2_HELMET = True  # False: geometria original J1
USE_R12C19J_HEAD_POSES = False  # True: recuperar casco y mascara de J
ENABLE_R13_01E = True  # False: R13.01D
ENABLE_R13_01G = True  # False: R13.01F
ENABLE_R13_02D = True  # False: recupera R13.02B
ENABLE_R13_02B = True  # False: recupera R13.02A
ENABLE_R13_02A = True  # False: recupera R13.01H
ENABLE_R13_01H = True  # False: R13.01G
ENABLE_R13_01F = True  # False: R13.01E
ENABLE_R13_01D = True  # False: R13.01C
ENABLE_R13_01C = True  # False: R13.01B
ENABLE_R13_01B = True  # False: R13.01A
ENABLE_R13_01A = True  # False: R13.01 original reconstruida
ENABLE_R13_01 = True  # Nueva pechera; False: referencia 21B
ENABLE_R12C21B_CHEST_SEATS = True  # Experimental: requiere contraparte 6 x 1 mm y ensayo fisico
ENABLE_R12C21A_ARM_SEATS = False  # False: recuperar EF sin asientos nuevos
ENABLE_R12C20EF = True  # False: geometria y vista D
SHOW_EF_BASE_UNDER = True  # False: base independiente a la derecha
ENABLE_R12C20D = True  # False: correa original, sin adaptacion D
ENABLE_R12C20C = True  # False: pieza amarilla F original
ENABLE_R12C20B = True  # False: espalda G sin adaptacion
ENABLE_R12C20A = True  # False: pechera original K
ENABLE_R12C19K = True  # False: volver a J5
SHOW_K_BASE = True  # Base independiente, a la derecha
SHOW_K_ACCESSORIES = False  # Activar inventario clasificado
SHOW_MAGNET_GUIDES = False  # True: mostrar planos de referencia, no imprimibles

def run():
    text = bpy.context.space_data.text if bpy.context.space_data and bpy.context.space_data.type == 'TEXT_EDITOR' else None
    folder = (Path(bpy.path.abspath(text.filepath)) if text and text.filepath else Path(__file__)).resolve().parent
    src_integracion=folder/"setup_R13_06B_integracion.py"
    ns_integracion={"__name__":"r13_06b","__file__":str(src_integracion)}
    exec(compile(src_integracion.read_bytes(),str(src_integracion),"exec"),ns_integracion)
    ns_integracion["preflight"](folder)
    # Preflight: fail before creating any scene objects if the package is incomplete.
    required = ('inventario.json', 'Body_validation.json', 'setup_body_master.py',
                'setup_body.py', 'body_controls.py', 'fix_shading.py',
                'R12C14_Report.json', 'R12C17B_Report.json', 'R12C19F_Poses.json', 'R12C19F_Magnetico.json', 'R12C19G_Report.json', 'ajuste_espalda_R12C19G.py', 'R12C19H_Poses.json', 'R12C19H1_Poses.json', 'R12C19I_Poses.json', 'R12C19J_Poses.json', 'R12C19J1_Poses.json', 'R12C19J2_Casco.npz', 'R12C19J2_Report.json', 'R12C19J3_Mascara.npz', 'R12C19J3_Report.json', 'R12C19J4_Casco.npz', 'R12C19J4_Report.json', 'R12C19J5_Poses.json', 'R12C19K_Accesorios.json', 'R12C20A_Pechera.npz', 'R12C20A_Report.json', 'R12C20B_Espalda.npz', 'R12C20B_Report.json', 'R12C20C_Amarilla.npz', 'R12C20C_Report.json', 'R12C20D_Correa.npz', 'R12C20D_Report.json', 'R12C20EF_Report.json', 'R12C20EF_P06_05.npz', 'R12C20EF_P06_06.npz', 'R12C20EF_P05_02.npz', 'R12C20EF_P05_03.npz')
    required += ('R12C21A_Report.json','magnet_arm_R12C21A.py','R12C21B_Report.json','magnet_chest_R12C21B.py')
    if ENABLE_R13_01: required += ('R13_01_Report.json','R13_01_Pechera.npz','setup_R13_01.py','magnet_chest_R13_01.py')
    if ENABLE_R13_01 and ENABLE_R13_01A: required += ('R13_01A_Report.json','R13_01A_Pechera.npz','setup_R13_01A.py','magnet_chest_R13_01A.py')
    if ENABLE_R13_01 and ENABLE_R13_01A and ENABLE_R13_01B: required += ('R13_01B_Report.json','R13_01B_Pechera.npz','R13_01B_Exterior.json','setup_R13_01B.py','magnet_chest_R13_01B.py')
    if ENABLE_R13_01 and ENABLE_R13_01A and ENABLE_R13_01B and ENABLE_R13_01C: required += ('R13_01C_Report.json','R13_01C_Pechera.npz','R13_01C_Exterior.json','setup_R13_01C.py','magnet_chest_R13_01C.py','R13_01C_Perimetro.json')
    if ENABLE_R13_01 and ENABLE_R13_01A and ENABLE_R13_01B and ENABLE_R13_01C and ENABLE_R13_01D: required += ('R13_01D_Report.json','R13_01D_Pechera.npz','R13_01D_Parameters.json','R13_01D_Grupos.npz','setup_R13_01D.py')
    if ENABLE_R13_01 and ENABLE_R13_01A and ENABLE_R13_01B and ENABLE_R13_01C and ENABLE_R13_01D and ENABLE_R13_01E: required += ('R13_01E_Report.json','R13_01E_Pechera.npz','R13_01E_Parameters.json','R13_01E_Grupos.npz','R13_01E_Base.npz','R13_01E_Relieves.npz','setup_R13_01E.py')
    if ENABLE_R13_01 and ENABLE_R13_01A and ENABLE_R13_01B and ENABLE_R13_01C and ENABLE_R13_01D and ENABLE_R13_01E and ENABLE_R13_01F: required += ('R13_01F_Report.json','R13_01F_Pechera.npz','R13_01F_Parameters.json','R13_01F_Grupos.npz','setup_R13_01F.py')
    if ENABLE_R13_01 and ENABLE_R13_01A and ENABLE_R13_01B and ENABLE_R13_01C and ENABLE_R13_01D and ENABLE_R13_01E and ENABLE_R13_01F and ENABLE_R13_01G: required += ('R13_01G_Report.json','R13_01G_Pechera.npz','R13_01G_Parameters.json','R13_01G_Grupos.npz','R13_01G_Carcasa.npz','R13_01G_Support.json','setup_R13_01G.py')
    if ENABLE_R13_01 and ENABLE_R13_01A and ENABLE_R13_01B and ENABLE_R13_01C and ENABLE_R13_01D and ENABLE_R13_01E and ENABLE_R13_01F and ENABLE_R13_01G and ENABLE_R13_01H: required += ('R13_01H_Report.json','R13_01H_Pechera.npz','R13_01H_Parameters.json','R13_01H_Grupos.npz','R13_01H_Carcasa.npz','R13_01H_Support.json','R13_01H_Base.npz','R13_01H_Relieves.npz','R13_01H_Normales.npz','setup_R13_01H.py')
    if ENABLE_R13_02D: required += ('R13_02D_Report.json','R13_02D_Pechera.npz','R13_02D_Grupos.npz','R13_02D_Normales.npz','setup_R13_02D.py','LEEME_R13_02D.md')
    if ENABLE_R13_02B: required += ('R13_02B_Report.json','R13_02B_Pechera.npz','R13_02B_Grupos.npz','R13_02B_Normales.npz','setup_R13_02B.py','LEEME_R13_02B.md')
    if ENABLE_R13_02A: required += ('R13_02A_Report.json','R13_02A_Pechera.npz','R13_02A_Fuente.npz','setup_R13_02A.py','LEEME_R13_02A.md')
    missing = [name for name in required if not (folder/name).is_file()]
    if missing:
        raise FileNotFoundError('Paquete incompleto. Extrae el ZIP completo. Faltan: '+', '.join(missing))
    for name, count in [('R12C14_Report.json', 5), ('R12C17B_Report.json', 2)]:
        seats = json.loads((folder/name).read_text(encoding='utf-8'))['seats']
        if len(seats) != count or any(np.asarray(s['center']).shape != (3,) or np.asarray(s['normal']).shape != (3,) or not np.isfinite(s['center']).all() or not np.isfinite(s['normal']).all() for s in seats):
            raise ValueError('Informe geometrico invalido: '+name)
    manifest = json.loads((folder/'inventario.json').read_text())
    for name, sha in manifest['body_sha256'].items():
        if hashlib.sha256((folder/name).read_bytes()).hexdigest()!=sha:
            raise ValueError('Cuerpo de referencia alterado: '+name)
    for row in manifest['components']:
        if hashlib.sha256((folder/'armadura_original'/row['file']).read_bytes()).hexdigest()!=row['sha256']:
            raise ValueError('Origen alterado: '+row['id'])
    pose_doc=json.loads((folder/'R12C19F_Poses.json').read_text(encoding='utf-8'))
    poses=pose_doc['reference_user_poses'] if USE_EXACT_USER_POSES else (pose_doc['reference_R12C19E_poses'] if USE_R12C19E_POSES else pose_doc['poses'])
    use_new=not (USE_EXACT_USER_POSES or USE_R12C19E_POSES or USE_R12C19F_POSES)
    rear_report=json.loads((folder/'R12C19G_Report.json').read_text(encoding='utf-8'))
    if use_new:
        poses=json.loads(json.dumps(poses));poses['P03_02']['t']=(np.asarray(poses['P03_02']['t'])+rear_report['back_translation_mm']).tolist();poses['P03_02']['status']='R12C19G: espalda aproximada 2 mm; geometria original base'
    hdoc=json.loads((folder/'R12C19H_Poses.json').read_text(encoding='utf-8'))
    h1doc=json.loads((folder/'R12C19H1_Poses.json').read_text(encoding='utf-8'))
    if use_new and ENABLE_R12C19H_PARTS:
        poses.update(hdoc['poses'])
        if not USE_R12C19H_ARM_POSES: poses.update(h1doc['poses'])
        if USE_SIDE_HINGES: poses.update(hdoc['alternative_lateral_poses'])
    idoc=json.loads((folder/'R12C19I_Poses.json').read_text(encoding='utf-8'))
    if use_new and ENABLE_R12C19I_BOOTS: poses.update(idoc['poses'])
    jdoc=json.loads((folder/'R12C19J_Poses.json').read_text(encoding='utf-8'))
    if use_new and ENABLE_R12C19J_HEAD: poses.update(jdoc['poses'])
    j1doc=json.loads((folder/'R12C19J1_Poses.json').read_text(encoding='utf-8'))
    if use_new and ENABLE_R12C19J_HEAD and not USE_R12C19J_HEAD_POSES: poses.update(j1doc['poses'])
    j5doc=json.loads((folder/'R12C19J5_Poses.json').read_text(encoding='utf-8'))
    use_j5=use_new and ENABLE_R12C19J_HEAD and not USE_R12C19J_HEAD_POSES and ENABLE_R12C19J2_HELMET and ENABLE_R12C19J3_MASK and ENABLE_R12C19J4_HELMET and ENABLE_R12C19J5_DISCS
    if use_j5: poses.update(j5doc['poses'])
    ids={row['id'] for row in manifest['components']}
    if not set(poses).issubset(ids): raise ValueError('Identificadores de pose no encontrados')
    for key,pose in poses.items():
        R=np.asarray(pose['R'],dtype=float);t=np.asarray(pose['t'],dtype=float)
        if R.shape!=(3,3) or t.shape!=(3,) or not np.isfinite(t).all() or not np.allclose(R.T@R,np.eye(3),atol=1e-8) or not np.isclose(np.linalg.det(R),1,atol=1e-8):
            raise ValueError('Pose no rigida: '+key)
    src=folder/'setup_body_master.py'
    ns={'__name__':'capibara_body_master','__file__':str(src)}
    exec(compile(src.read_bytes(),str(src),'exec'),ns)
    root=ns['run']()
    main=root.users_collection[0]; main.name='Capibara_R12C19J1_Editable'
    root['assembly_revision']='R12C19J1'; root['assembly_status']='R12C19J1: casco y mascara candidatos, ajuste parcial de orejas y borde; NO validado; botas, brazos y laterales conservados; soportes espalda experimentales; NO imprimir';root['back_magnet_assignment']='back_L/back_R -> P03_02; back_lower -> P05_04'
    container=bpy.data.collections.new('Armadura_original_INVENTARIO'); main.children.link(container)
    ref=bpy.data.collections.new('Referencia_base_y_cuerpo_original'); main.children.link(ref)
    # Use consistent translations for each plate to keep its original arrangement.
    # Coordinates remain mm. No rotations/scales/deformations are applied.
    armroot=bpy.data.objects.new('Armadura_master_R12C19J1',None);main.objects.link(armroot);armroot.parent=root;armroot.empty_display_size=4
    mat=bpy.data.materials.new('Armadura_original_color_inspeccion');mat.diffuse_color=(.32,.25,.47,1)
    mref=bpy.data.materials.new('Referencia_original_color_inspeccion');mref.diffuse_color=(.43,.43,.43,1)
    objects=[]
    for plate in manifest['plates']:
        n=plate['plate']; rows=[x for x in manifest['components'] if x['plate']==n]
        coll=bpy.data.collections.new(f'P{n:02d}_Originales'); (container if n<7 else ref).children.link(coll)
        lo=np.min([x['min_mm'] for x in rows],axis=0); hi=np.max([x['max_mm'] for x in rows],axis=0)
        # Inventory grid to the right, no overlap with body. 340 mm pitch.
        target=np.array([240+340*((n-1)%3),340*((n-1)//3),0.0]); delta=target-np.array([(lo[0]+hi[0])/2,(lo[1]+hi[1])/2,lo[2]])
        holder=bpy.data.objects.new(f'Placa_{n:02d}_traslacion',None);coll.objects.link(holder);holder.parent=armroot;holder.location=Vector(delta);holder.empty_display_size=3
        holder['source_translation_mm']=delta.tolist()
        for row in rows:
            with np.load(folder/'armadura_original'/row['file'],allow_pickle=False) as d:
                v=d['vertices']; f=d['faces']
            if len(v)!=row['vertices'] or len(f)!=row['triangles']:raise ValueError('Topologia inesperada '+row['id'])
            # Keep mesh pivot in the center of the individual part for later fitting.
            center=(np.asarray(row['min_mm'])+np.asarray(row['max_mm']))/2
            mesh=bpy.data.meshes.new(row['name']+'_mesh');mesh.from_pydata((v.astype(np.float64)-center).tolist(),[],f.tolist());mesh.update()
            if len(mesh.polygons)!=len(f):raise RuntimeError('Importacion incompleta: '+row['id'])
            ob=bpy.data.objects.new(row['name'],mesh);coll.objects.link(ob);ob.parent=holder;ob.location=Vector(center);ob.scale=(1,1,1)
            ob['id_original']=row['id'];ob['source']=row['source'];ob['triangles']=row['triangles'];ob['source_center_mm']=center.tolist();ob['identification']=row['identification'];ob['status']='Original; posicion de inventario, no ensamblado'
            mesh.materials.append(mat if n<7 else mref);ob.color=mesh.materials[0].diffuse_color
            objects.append(ob)
    assembled=bpy.data.collections.new('Armadura_01_Torso_POSICION_PROVISIONAL');main.children.link(assembled)
    new_coll=bpy.data.collections.new('Armadura_02_Laterales_y_brazos_CANDIDATOS');main.children.link(new_coll)
    boot_coll=bpy.data.collections.new('Armadura_03_Botas_CANDIDATOS');main.children.link(boot_coll)
    head_coll=bpy.data.collections.new('Armadura_04_Casco_y_mascara_CANDIDATOS');main.children.link(head_coll)
    disc_coll=bpy.data.collections.new('Armadura_05_Discos_laterales_casco_CANDIDATOS');main.children.link(disc_coll)
    # The source coordinates remain unchanged; only local object transforms are set.
    gold=bpy.data.materials.new('Dorado_inspeccion');gold.diffuse_color=(.65,.40,.10,1)
    for ob in objects:
        key=ob['id_original']
        if key not in poses:continue
        pose=poses[key];R=np.asarray(pose['R']);t=np.asarray(pose['t']);c=np.asarray(ob['source_center_mm'])
        T=np.eye(4);T[:3,:3]=R;T[:3,3]=R@c+t
        for coll in list(ob.users_collection):coll.objects.unlink(ob)
        (disc_coll if key in j5doc['poses'] else head_coll if key in jdoc['poses'] else boot_coll if key in idoc['poses'] else new_coll if key in hdoc['poses'] else assembled).objects.link(ob);ob.parent=armroot;ob.matrix_parent_inverse=Matrix.Identity(4);ob.matrix_basis=Matrix(T.tolist())
        ob['status']=pose['status'];ob['pose_revision']=('R12C19J' if USE_R12C19J_HEAD_POSES else 'R12C19J1') if key in jdoc['poses'] else 'R12C19I' if key in idoc['poses'] else ('R12C19H1' if key in h1doc['poses'] and not USE_R12C19H_ARM_POSES else 'R12C19H') if key in hdoc['poses'] else ('R12C19G' if use_new else 'referencia');ob['pose_matrix_source']=json.dumps(pose)
        if key in ('P03_01','P05_04','P01_02'):ob.data.materials[0]=gold;ob.color=gold.diffuse_color
        assert all(abs(x-1)<1e-6 for x in ob.scale)
    # J5: the disks follow rigid helmet transforms, but remain separate editable meshes.
    if use_j5:
        helmet=next(o for o in objects if o['id_original']=='P01_01')
        for ob in objects:
            if ob['id_original'] not in j5doc['poses']: continue
            rel=helmet.matrix_basis.inverted() @ ob.matrix_basis.copy()
            ob.parent=helmet;ob.matrix_parent_inverse=Matrix.Identity(4);ob.matrix_basis=rel
            ob['pose_revision']='R12C19J5';ob['identification']='Disco lateral de casco, candidato'
            ob.data.materials[0]=gold;ob.color=gold.diffuse_color
            assert all(abs(x-1)<1e-5 for x in ob.scale)
    # R12C19J2: reversible editable helmet shape key. The inventory source stays byte-identical.
    helmet_report=json.loads((folder/'R12C19J2_Report.json').read_text(encoding='utf-8'))
    if use_new and ENABLE_R12C19J_HEAD and not USE_R12C19J_HEAD_POSES and ENABLE_R12C19J2_HELMET:
        helmet=next(o for o in objects if o['id_original']=='P01_01')
        target=folder/'R12C19J2_Casco.npz'
        if hashlib.sha256(target.read_bytes()).hexdigest()!=helmet_report['geometry_sha256']:
            raise ValueError('Casco R12C19J2: hash incorrecto')
        with np.load(target,allow_pickle=False) as data, np.load(folder/'armadura_original'/'P01_01.npz',allow_pickle=False) as original:
            vv=data['vertices']; ff=data['faces']
            if vv.shape!=original['vertices'].shape or not np.array_equal(ff,original['faces']) or not np.isfinite(vv).all():
                raise ValueError('Casco R12C19J2: topologia distinta')
        center=np.asarray(helmet['source_center_mm']); coords=(vv-center).astype(np.float32).ravel()
        helmet.shape_key_add(name='Basis',from_mix=False)
        key=helmet.shape_key_add(name='R12C19J2_Ajuste_orejas_y_coronilla',from_mix=False)
        key.data.foreach_set('co',coords);key.value=1.0
        helmet.data.update()
        helmet['status']='R12C19J2: geometria candidata mediante shape key reversible; no imprimir'
        helmet['helmet_revision']='R12C19J2'
    bpy.data.texts.new('R12C19J2_Report.json').write(json.dumps(helmet_report,indent=2))
    root['assembly_revision']='R12C19J2'
    root['assembly_status']='R12C19J2: casco corregido experimental; mascara y cuerpo conservados; NO imprimir'
    main.name='Capibara_R12C19J2_Editable'
    # J3: reversible local mask edge correction, only with J2 helmet and J1 pose.
    mask_report=json.loads((folder/'R12C19J3_Report.json').read_text(encoding='utf-8'))
    if use_new and ENABLE_R12C19J_HEAD and not USE_R12C19J_HEAD_POSES and ENABLE_R12C19J2_HELMET and ENABLE_R12C19J3_MASK:
        mask=next(o for o in objects if o['id_original']=='P01_02')
        target=folder/'R12C19J3_Mascara.npz'
        if hashlib.sha256(target.read_bytes()).hexdigest()!=mask_report['geometry_sha256']:
            raise ValueError('Mascara J3: hash incorrecto')
        with np.load(target,allow_pickle=False) as data, np.load(folder/'armadura_original'/'P01_02.npz',allow_pickle=False) as original:
            vv=data['vertices']; ff=data['faces']
            if vv.shape!=original['vertices'].shape or not np.array_equal(ff,original['faces']) or not np.isfinite(vv).all():
                raise ValueError('Mascara J3: topologia distinta')
        center=np.asarray(mask['source_center_mm']);coords=(vv-center).astype(np.float32).ravel()
        mask.shape_key_add(name='Basis',from_mix=False)
        key=mask.shape_key_add(name='R12C19J3_Ajuste_borde_mascara',from_mix=False)
        key.data.foreach_set('co',coords);key.value=1.0;mask.data.update()
        mask['status']='J3: ajuste de borde experimental reversible; no imprimir'
    bpy.data.texts.new('R12C19J3_Report.json').write(json.dumps(mask_report,indent=2))
    root['assembly_revision']='R12C19J3'
    root['assembly_status']='J3: ajuste local mascara; casco J2 conservado; NO imprimir'
    main.name='Capibara_R12C19J3_Editable'
    # J4: relative key adds only the delta to J2. J3 mask stays unchanged.
    j4report=json.loads((folder/'R12C19J4_Report.json').read_text(encoding='utf-8'))
    if use_new and ENABLE_R12C19J_HEAD and not USE_R12C19J_HEAD_POSES and ENABLE_R12C19J2_HELMET and ENABLE_R12C19J3_MASK and ENABLE_R12C19J4_HELMET:
        helmet=next(o for o in objects if o['id_original']=='P01_01')
        target=folder/'R12C19J4_Casco.npz'
        if hashlib.sha256(target.read_bytes()).hexdigest()!=j4report['geometry_sha256']:
            raise ValueError('Casco J4: hash incorrecto')
        with np.load(target,allow_pickle=False) as data, np.load(folder/'R12C19J2_Casco.npz',allow_pickle=False) as prior:
            vv=data['vertices']; ff=data['faces']
            if vv.shape!=prior['vertices'].shape or not np.array_equal(ff,prior['faces']) or not np.isfinite(vv).all():
                raise ValueError('Casco J4: topologia distinta')
        center=np.asarray(helmet['source_center_mm']); coords=(vv-center).astype(np.float32).ravel()
        prior_key=helmet.data.shape_keys.key_blocks['R12C19J2_Ajuste_orejas_y_coronilla']
        key=helmet.shape_key_add(name='R12C19J4_Ajuste_lengueta_y_borde',from_mix=False)
        key.relative_key=prior_key
        key.data.foreach_set('co',coords);key.value=1.0;helmet.data.update()
        helmet['status']='J4: ajuste local reversible, no imprimir'
    bpy.data.texts.new('R12C19J4_Report.json').write(json.dumps(j4report,indent=2))
    root['assembly_revision']='R12C19J4'
    root['assembly_status']='J4: ajuste experimental lengueta y borde superior; NO imprimir'
    main.name='Capibara_R12C19J4_Editable'
    bpy.data.texts.new('R12C19J5_Poses.json').write(json.dumps(j5doc,indent=2))
    if use_j5:
        root['assembly_revision']='R12C19J5'
        root['assembly_status']='J5: discos laterales originales, posicion candidata; casco J4 y mascara J3 conservados; NO imprimir'
        main.name='Capibara_R12C19J5_Editable'
    # K: classification only for unknown parts; independent base is a rigid candidate assembly.
    kdoc=json.loads((folder/'R12C19K_Accesorios.json').read_text(encoding='utf-8'))
    if use_j5 and ENABLE_R12C19K:
        stand_coll=bpy.data.collections.new('Armadura_06_Base_independiente_CANDIDATA');main.children.link(stand_coll)
        acc_coll=bpy.data.collections.new('Armadura_07_Accesorios_CLASIFICADOS');main.children.link(acc_coll)
        k_groups={}
        for group in kdoc['groups']:
            c=bpy.data.collections.new(group['name']);acc_coll.children.link(c);k_groups[group['name']]=c
        byid={o['id_original']:o for o in objects}
        assert not set(kdoc['inspection_layout']) & set(poses)
        assert not set(kdoc['base_poses']) & set(poses)
        def place_k(key,pose,coll):
            ob=byid[key];R=np.asarray(pose['R']);t=np.asarray(pose['t']);c=np.asarray(ob['source_center_mm'])
            if not np.allclose(R.T@R,np.eye(3),atol=1e-8) or not np.isclose(np.linalg.det(R),1,atol=1e-8):raise ValueError('Pose K no rigida: '+key)
            T=np.eye(4);T[:3,:3]=R;T[:3,3]=R@c+t
            for old_coll in list(ob.users_collection):old_coll.objects.unlink(ob)
            coll.objects.link(ob);ob.parent=armroot;ob.matrix_parent_inverse=Matrix.Identity(4);ob.matrix_basis=Matrix(T.tolist())
            ob['status']=pose['status'];ob['pose_revision']='R12C19K';ob['pose_matrix_source']=json.dumps(pose)
            assert all(abs(x-1)<1e-6 for x in ob.scale)
            return ob
        for key,pose in kdoc['inspection_layout'].items():
            ob=place_k(key,pose,k_groups[pose['group']]);ob['identification']='Familia geometrica; montaje pendiente'
        pedestal=place_k('P07_01',kdoc['base_poses']['P07_01'],stand_coll)
        disc=place_k('P07_02',kdoc['base_poses']['P07_02'],stand_coll)
        pedestal.name='Base_original_P07_01';disc.name='Disco_decorativo_P07_02'
        rel=pedestal.matrix_basis.inverted() @ disc.matrix_basis.copy()
        disc.parent=pedestal;disc.matrix_parent_inverse=Matrix.Identity(4);disc.matrix_basis=rel
        pedestal.data.materials[0]=mat;disc.data.materials[0]=gold
        stand_coll.hide_viewport=not SHOW_K_BASE;stand_coll.hide_render=True
        acc_coll.hide_viewport=not SHOW_K_ACCESSORIES;acc_coll.hide_render=True
        assert len(stand_coll.objects)==2 and sum(len(c.objects) for c in k_groups.values())==28
        root['assembly_revision']='R12C19K';root['assembly_status']='K: base candidata independiente, 28 accesorios clasificados sin montaje confirmado; NO imprimir'
        main.name='Capibara_R12C19K_Editable'
    bpy.data.texts.new('R12C19K_Accesorios.json').write(json.dumps(kdoc,indent=2))
    # R12C20A: reversible chest adaptation in source-local coordinates.
    c20doc=json.loads((folder/'R12C20A_Report.json').read_text(encoding='utf-8'))
    if use_j5 and ENABLE_R12C19K and ENABLE_R12C20A:
        chest=next(o for o in objects if o['id_original']=='P03_01')
        target=folder/'R12C20A_Pechera.npz'
        if hashlib.sha256(target.read_bytes()).hexdigest()!=c20doc['geometry_sha256']:
            raise ValueError('Pechera R12C20A: hash incorrecto')
        with np.load(target,allow_pickle=False) as data, np.load(folder/'armadura_original'/'P03_01.npz',allow_pickle=False) as original:
            vv=data['vertices']; ff=data['faces']
            if vv.shape!=original['vertices'].shape or not np.array_equal(ff,original['faces']) or not np.isfinite(vv).all():
                raise ValueError('Pechera R12C20A: topologia distinta')
        center=np.asarray(chest['source_center_mm']);coords=(vv-center).astype(np.float32).ravel()
        chest.shape_key_add(name='Basis',from_mix=False)
        key=chest.shape_key_add(name='R12C20A_Ajuste_curvatura_pechera',from_mix=False)
        key.data.foreach_set('co',coords);key.value=1.0;chest.data.update()
        chest['status']='R12C20A: ajuste axial reversible; asientos magneticos pendientes; NO imprimir'
        root['assembly_revision']='R12C20A';root['assembly_status']='R12C20A: pechera adaptada experimental; resto K conservado; NO imprimir'
        main.name='Capibara_R12C20A_Editable'
    bpy.data.texts.new('R12C20A_Report.json').write(json.dumps(c20doc,indent=2))
    # R12C20B: reversible rear shell adaptation, keep G magnetic footprint and pose.
    b20doc=json.loads((folder/'R12C20B_Report.json').read_text(encoding='utf-8'))
    if use_new and ENABLE_R12C20B:
        back=next(o for o in objects if o['id_original']=='P03_02')
        target=folder/'R12C20B_Espalda.npz'
        if hashlib.sha256(target.read_bytes()).hexdigest()!=b20doc['geometry_sha256']:
            raise ValueError('Espalda R12C20B: hash incorrecto')
        with np.load(target,allow_pickle=False) as data, np.load(folder/'armadura_original'/'P03_02.npz',allow_pickle=False) as original:
            vv=data['vertices']; ff=data['faces']
            if vv.shape!=original['vertices'].shape or not np.array_equal(ff,original['faces']) or not np.isfinite(vv).all():
                raise ValueError('Espalda R12C20B: topologia distinta')
        center=np.asarray(back['source_center_mm']);coords=(vv-center).astype(np.float32).ravel()
        back.shape_key_add(name='Basis',from_mix=False)
        key=back.shape_key_add(name='R12C20B_Ajuste_curvatura_espalda',from_mix=False)
        key.data.foreach_set('co',coords);key.value=1.0;back.data.update()
        back['curvature_revision']='R12C20B';back['curvature_status']='Ajuste axial reversible; huellas G preservadas; NO imprimir'
        root['assembly_revision']='R12C20B';root['assembly_status']='R12C20B: espalda adaptada experimental; pechera A conservada; NO imprimir'
        main.name='Capibara_R12C20B_Editable'
    bpy.data.texts.new('R12C20B_Report.json').write(json.dumps(b20doc,indent=2))
    # R12C20C: reversible lower rear yellow part adaptation; no magnet cuts.
    cdoc=json.loads((folder/'R12C20C_Report.json').read_text(encoding='utf-8'))
    if use_new and ENABLE_R12C20B and ENABLE_R12C20C:
        yellow=next(o for o in objects if o['id_original']=='P05_04')
        target=folder/'R12C20C_Amarilla.npz'
        if hashlib.sha256(target.read_bytes()).hexdigest()!=cdoc['geometry_sha256']:
            raise ValueError('Amarilla R12C20C: hash incorrecto')
        with np.load(target,allow_pickle=False) as data, np.load(folder/'armadura_original'/'P05_04.npz',allow_pickle=False) as original:
            vv=data['vertices']; ff=data['faces']
            if vv.shape!=original['vertices'].shape or not np.array_equal(ff,original['faces']) or not np.isfinite(vv).all():
                raise ValueError('Amarilla R12C20C: topologia distinta')
        center=np.asarray(yellow['source_center_mm']);coords=(vv-center).astype(np.float32).ravel()
        yellow.shape_key_add(name='Basis',from_mix=False)
        key=yellow.shape_key_add(name='R12C20C_Ajuste_pieza_amarilla',from_mix=False)
        key.data.foreach_set('co',coords);key.value=1.0;yellow.data.update()
        yellow['status']='R12C20C: ajuste reversible; cavidad original deformada, NO instalar iman; NO imprimir'
        root['assembly_revision']='R12C20C';root['assembly_status']='R12C20C: pieza amarilla adaptada; tercer iman pendiente; NO imprimir'
        main.name='Capibara_R12C20C_Editable'
    bpy.data.texts.new('R12C20C_Report.json').write(json.dumps(cdoc,indent=2))
    # R12C20D: reversible belt geometry, same pose and topology.
    ddoc=json.loads((folder/'R12C20D_Report.json').read_text(encoding='utf-8'))
    if use_new and ENABLE_R12C20B and ENABLE_R12C20C and ENABLE_R12C20D:
        belt=next(o for o in objects if o['id_original']=='P05_01')
        target=folder/'R12C20D_Correa.npz'
        if hashlib.sha256(target.read_bytes()).hexdigest()!=ddoc['geometry_sha256']:
            raise ValueError('Correa R12C20D: hash incorrecto')
        with np.load(target,allow_pickle=False) as data, np.load(folder/'armadura_original'/'P05_01.npz',allow_pickle=False) as original:
            vv=data['vertices']; ff=data['faces']
            if vv.shape!=original['vertices'].shape or not np.array_equal(ff,original['faces']) or not np.isfinite(vv).all():
                raise ValueError('Correa R12C20D: topologia distinta')
        center=np.asarray(belt['source_center_mm']);coords=(vv-center).astype(np.float32).ravel()
        belt.shape_key_add(name='Basis',from_mix=False)
        key=belt.shape_key_add(name='R12C20D_Ajuste_correa_inferior',from_mix=False)
        key.data.foreach_set('co',coords);key.value=1.0;belt.data.update()
        belt['status']='R12C20D: ajuste radial y vertical reversible; montaje y asientos pendientes; NO imprimir'
        root['assembly_revision']='R12C20D';root['assembly_status']='R12C20D: correa adaptada; interfaces y montaje pendientes; NO imprimir'
        main.name='Capibara_R12C20D_Editable'
    bpy.data.texts.new('R12C20D_Report.json').write(json.dumps(ddoc,indent=2))
    # EF: local outer shell reduction and compact boots. Source meshes and original poses stay intact.
    efdoc=json.loads((folder/'R12C20EF_Report.json').read_text(encoding='utf-8'))
    use_ef=(use_j5 and ENABLE_R12C19K and ENABLE_R12C20A and ENABLE_R12C20B and ENABLE_R12C20C and ENABLE_R12C20D and ENABLE_R12C20EF and ENABLE_R12C19H_PARTS and not USE_R12C19H_ARM_POSES and ENABLE_R12C19I_BOOTS)
    if use_ef:
        for group in ('arms','boots'):
            for ident, info in efdoc[group].items():
                ob=next(o for o in objects if o['id_original']==ident)
                target=folder/info['file']
                if hashlib.sha256(target.read_bytes()).hexdigest()!=info['sha256']:
                    raise ValueError('EF: hash incorrecto '+ident)
                with np.load(target,allow_pickle=False) as data, np.load(folder/'armadura_original'/(ident+'.npz'),allow_pickle=False) as original:
                    vv=data['vertices'];ff=data['faces']
                    if vv.shape!=original['vertices'].shape or not np.array_equal(ff,original['faces']) or not np.isfinite(vv).all():
                        raise ValueError('EF: topologia distinta '+ident)
                coords=(vv-np.asarray(ob['source_center_mm'])).astype(np.float32).ravel()
                ob.shape_key_add(name='Basis',from_mix=False)
                key=ob.shape_key_add(name='R12C20EF_Compactar_'+ident,from_mix=False)
                key.data.foreach_set('co',coords);key.value=1.0;ob.data.update()
                ob['status']='EF: adaptacion experimental reversible; NO imprimir; imanes y encastres pendientes'
        if SHOW_EF_BASE_UNDER and SHOW_K_BASE:
            pedestal.location+=Vector(efdoc['base']['translation_mm'])
            pedestal['status']='EF: base bajo figura para inspeccion; apoyo y estabilidad pendientes'
        root['assembly_revision']='R12C20EF';root['assembly_status']='EF: conjunto principal en revision visual; accesorios pendientes; NO imprimir'
        main.name='Capibara_R12C20EF_Editable'
    bpy.data.texts.new('R12C20EF_Report.json').write(json.dumps(efdoc,indent=2))
    container.hide_viewport=True;container.hide_render=True
    ref.hide_viewport=True;ref.hide_render=True
    pose_text=bpy.data.texts.new('R12C19F_Poses.json');pose_text.write(json.dumps(pose_doc,indent=2))
    bpy.data.texts.new('R12C19J1_Poses_Activas.json').write(json.dumps(poses,indent=2))
    assert len(assembled.objects)==4
    assert len(new_coll.objects)==(4 if use_new and ENABLE_R12C19H_PARTS else 0)
    assert len(boot_coll.objects)==(2 if use_new and ENABLE_R12C19I_BOOTS else 0)
    assert len(disc_coll.objects)==(2 if use_j5 else 0)
    assert len(head_coll.objects)==(2 if use_new and ENABLE_R12C19J_HEAD else 0)
    bpy.data.texts.new('R12C19J1_Poses.json').write(json.dumps(j1doc,indent=2))
    bpy.data.texts.new('R12C19J_Poses.json').write(json.dumps(jdoc,indent=2))
    bpy.data.texts.new('R12C19I_Poses.json').write(json.dumps(idoc,indent=2))
    bpy.data.texts.new('R12C19H_Poses.json').write(json.dumps(hdoc,indent=2))
    bpy.data.texts.new('R12C19H1_Poses.json').write(json.dumps(h1doc,indent=2))
    # Preserve the current body and present an overview that can be narrowed by hiding inventory collections.
    bpy.context.view_layer.update()
    assert len([o for o in root.children if o.type=='MESH'])==13
    assert len(objects)==len(manifest['components'])==56
    if use_new and ENABLE_REAR_SEATS:
        src=folder/'ajuste_espalda_R12C19G.py'
        ns={'__name__':'rear_seat_builder','__file__':str(src)};exec(compile(src.read_bytes(),str(src),'exec'),ns)
        back=next(o for o in objects if o['id_original']=='P03_02')
        result=ns['validate_and_build'](back,armroot,main,rear_report);root['rear_seat_validation']=result['status']
    else:root['rear_seat_validation']='DISABLED_REFERENCE'
    bpy.data.texts.new('R12C19G_Report.json').write(json.dumps(rear_report,indent=2))
    mag21=json.loads((folder/'R12C21A_Report.json').read_text(encoding='utf-8'))
    bpy.data.texts.new('R12C21A_Report.json').write(json.dumps(mag21,indent=2))
    if use_ef and ENABLE_R12C21A_ARM_SEATS:
        src=folder/'magnet_arm_R12C21A.py';ns={'__name__':'arm_seats_21A','__file__':str(src)}
        exec(compile(src.read_bytes(),str(src),'exec'),ns)
        result21=ns['build'](objects,armroot,main,mag21);root['R12C21A_arm_seat_validation']=result21['status']
        root['assembly_revision']='R12C21A';root['assembly_status']='21A: asientos brazos experimentales; verificar resultado en Text Editor; NO imprimir'
        main.name='Capibara_R12C21A_Editable'
    else:root['R12C21A_arm_seat_validation']='DISABLED_REFERENCE'

    mag21b=json.loads((folder/'R12C21B_Report.json').read_text(encoding='utf-8'))
    bpy.data.texts.new('R12C21B_Report.json').write(json.dumps(mag21b,indent=2))
    if use_ef and ENABLE_R12C21B_CHEST_SEATS and not ENABLE_R13_01:
        src=folder/'magnet_chest_R12C21B.py';ns={'__name__':'chest_seats_21B','__file__':str(src)}
        exec(compile(src.read_bytes(),str(src),'exec'),ns)
        result21b=ns['build'](objects,armroot,main,mag21b)
        root['R12C21B_chest_seat_validation']=result21b['status']
        root['assembly_revision']='R12C21B';root['assembly_status']='21B: pechera candidata con discos 6 x 1 mm; comprobar validacion y fuerza; NO imprimir'
        main.name='Capibara_R12C21B_Editable'
    else:root['R12C21B_chest_seat_validation']='DISABLED_REFERENCE'

    report=bpy.data.texts.new('R12C19C_Inventario.json');report.write(json.dumps(manifest,indent=2))
    for ob in bpy.context.selected_objects:ob.select_set(False)
    root.select_set(True);bpy.context.view_layer.objects.active=root
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':
                s=area.spaces.active;s.clip_end=5000;s.shading.color_type='MATERIAL';s.region_3d.view_location=Vector((0,0,30)) if use_ef and SHOW_EF_BASE_UNDER and SHOW_K_BASE else Vector((55,0,40)) if use_j5 and ENABLE_R12C19K and SHOW_K_BASE else Vector((0,0,46));s.region_3d.view_distance=280 if use_ef and SHOW_EF_BASE_UNDER and SHOW_K_BASE else 340 if use_j5 and ENABLE_R12C19K and SHOW_K_BASE else 215;s.overlay.show_relationship_lines=False
    # Inspection only: no solid magnet or cutting tools added to the body.
    magdoc=json.loads((folder/'R12C19F_Magnetico.json').read_text(encoding='utf-8'))
    bpy.data.texts.new('R12C19F_Magnetico.json').write(json.dumps(magdoc,indent=2))
    if not USE_EXACT_USER_POSES and not USE_R12C19E_POSES:
        guides=bpy.data.collections.new('R12C19F_GUIAS_MAGNETICAS_NO_IMPRIMIR');main.children.link(guides)
        def circle_guide(name, center, normal, radius, color):
            center=Vector(center);normal=Vector(normal).normalized()
            u=normal.cross(Vector((1,0,0))).normalized();v=normal.cross(u).normalized()
            import math
            verts=[tuple(center+radius*(math.cos(2*math.pi*i/64)*u+math.sin(2*math.pi*i/64)*v)) for i in range(64)]
            verts.extend([tuple(center),tuple(center+3*normal)])
            edges=[(i,(i+1)%64) for i in range(64)]+[(64,65)]
            mesh=bpy.data.meshes.new(name+'_wire');mesh.from_pydata(verts,edges,[]);mesh.update()
            ob=bpy.data.objects.new(name,mesh);guides.objects.link(ob);ob.parent=armroot;ob.display_type='WIRE';ob.show_in_front=True;ob.color=color;ob.hide_render=True;ob['status']='GUIA DE INSPECCION; no exportar ni imprimir'
        for key in ('back_L','back_R','back_lower'):
            a=magdoc['rear_body_guides'][key];circle_guide('Actual_'+key,a['active_face_center_mm'],a['outward_axis'],3,(.1,.65,.3,1))
        circle_guide('Amarilla_fondo_original_4_61mm',magdoc['yellow']['floor_center_R12C19F_mm'],(0,-1,0),2.305,(1,.65,.1,1))
        circle_guide('Amarilla_cara_hipotetica_2_7mm',magdoc['body']['hypothetical_yellow_face_2_7mm_disk_R12C19F_mm'],(0,-1,0),2.305,(1,.65,.1,1))
        circle_guide('Objetivo_cuerpo_2_4mm_NO_VALIDADO',magdoc['body']['target_body_face_at_2_4mm_mm'],(0,1,0),3,(.1,.55,1,1))
        if use_new:
            for s in rear_report['seats']:
                c=Vector(s['center']);n=Vector(s['normal']);circle_guide('R12C19G_'+s['name']+'_cara_imantada_objetivo',c+n*s['dry_face_gap_mm'],-n,3,(.1,.6,1,1));circle_guide('R12C19G_'+s['name']+'_boca_soporte',c+n*s['mouth_mm'],n,4.7,(.9,.55,.1,1))
        if use_new and ENABLE_R12C20B and ENABLE_R12C20C:
            candidate=cdoc['magnetic'];axis=Vector(candidate['candidate_axis'])
            circle_guide('R12C20C_CUERPO_OBJETIVO_6mm_NO_VALIDADO',candidate['candidate_body_face_mm'],axis,3,(.1,.65,1,1))
            circle_guide('R12C20C_AMARILLA_CONTRAPARTE_4mm_HIPOTETICA',candidate['hypothetical_yellow_face_mm'],-axis,2,(1,.65,.1,1))
        if use_ef:
            for row21 in mag21['rows']:
                c=Vector(row21['center']);n=Vector(row21['normal'])
                circle_guide('21A_CUERPO_'+row21['name'],c,n,3,(.1,.65,.3,1))
                circle_guide('21A_OBJETIVO_'+row21['name'],c+n*2.3,-n,3,(.9,.55,.1,1))
        if use_ef and ENABLE_R12C21B_CHEST_SEATS and not ENABLE_R13_01:
            for seat in mag21b['chest_proposed_seats']:
                c=Vector(seat['center']);n=Vector(seat['normal']);circle_guide('21B_'+seat['name']+'_cara_6x1_CANDIDATA',c+n*seat['dry_face_gap_mm'],-n,3,(.1,.7,1,1));circle_guide('21B_'+seat['name']+'_fondo',c+n*seat['floor_mm'],n,3.1,(.9,.65,.1,1))
        guides.hide_viewport=not SHOW_MAGNET_GUIDES;guides.hide_render=True
    if use_ef and ENABLE_R13_01:
        src=folder/('setup_R13_02D.py' if ENABLE_R13_02D and ENABLE_R13_02B and ENABLE_R13_02A and ENABLE_R13_01A and ENABLE_R13_01B and ENABLE_R13_01C and ENABLE_R13_01D and ENABLE_R13_01E and ENABLE_R13_01F and ENABLE_R13_01G and ENABLE_R13_01H else 'setup_R13_02B.py' if ENABLE_R13_02B and ENABLE_R13_02A and ENABLE_R13_01A and ENABLE_R13_01B and ENABLE_R13_01C and ENABLE_R13_01D and ENABLE_R13_01E and ENABLE_R13_01F and ENABLE_R13_01G and ENABLE_R13_01H else 'setup_R13_02A.py' if ENABLE_R13_02A and ENABLE_R13_01A and ENABLE_R13_01B and ENABLE_R13_01C and ENABLE_R13_01D and ENABLE_R13_01E and ENABLE_R13_01F and ENABLE_R13_01G and ENABLE_R13_01H else 'setup_R13_01H.py' if ENABLE_R13_01A and ENABLE_R13_01B and ENABLE_R13_01C and ENABLE_R13_01D and ENABLE_R13_01E and ENABLE_R13_01F and ENABLE_R13_01G and ENABLE_R13_01H else 'setup_R13_01G.py' if ENABLE_R13_01A and ENABLE_R13_01B and ENABLE_R13_01C and ENABLE_R13_01D and ENABLE_R13_01E and ENABLE_R13_01F and ENABLE_R13_01G else 'setup_R13_01F.py' if ENABLE_R13_01A and ENABLE_R13_01B and ENABLE_R13_01C and ENABLE_R13_01D and ENABLE_R13_01E and ENABLE_R13_01F else 'setup_R13_01E.py' if ENABLE_R13_01A and ENABLE_R13_01B and ENABLE_R13_01C and ENABLE_R13_01D and ENABLE_R13_01E else 'setup_R13_01D.py' if ENABLE_R13_01A and ENABLE_R13_01B and ENABLE_R13_01C and ENABLE_R13_01D else 'setup_R13_01C.py' if ENABLE_R13_01A and ENABLE_R13_01B and ENABLE_R13_01C else 'setup_R13_01B.py' if ENABLE_R13_01A and ENABLE_R13_01B else 'setup_R13_01A.py' if ENABLE_R13_01A else 'setup_R13_01.py'); ns={'__name__':'r13_setup','__file__':str(src)}; exec(compile(src.read_bytes(),str(src),'exec'),ns)
        ns['install'](folder,objects,armroot,main,root)
    ns_integracion["install"](folder,objects,armroot,main,root)
    print(root['assembly_revision']+': 13 piezas del cuerpo + '+str(len(poses))+' originales posicionadas en cuerpo; base y accesorios K en colecciones separadas. Resultado soportes: '+root['rear_seat_validation']+'. Guardar como .blend. NO imprimir.')
    return root

if __name__=='__main__':run()
