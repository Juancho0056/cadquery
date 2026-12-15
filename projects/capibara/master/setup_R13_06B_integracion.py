"""Integrate unmodified assembly-coordinate meshes in master. Blender runtime not tested."""
import bpy, numpy as np, json, hashlib, math
from mathutils import Matrix, Vector

def preflight(folder):
    rows=json.loads((folder/'R13_06B_Integracion.json').read_text(encoding='utf-8'))['parts']
    for r in rows:
        path=folder/r['file']
        if hashlib.sha256(path.read_bytes()).hexdigest()!=r['sha256']:raise ValueError('Hash incorrecto: '+r['id'])
        with np.load(path,allow_pickle=False) as d:
            v=d['vertices'];f=d['faces']
            if v.shape!=(r['vertices'],3) or f.shape!=(r['faces'],3) or not np.isfinite(v).all() or f.min()<0 or f.max()>=len(v):raise ValueError('Geometria incorrecta: '+r['id'])
    return rows

def install(folder,objects,armroot,main,root):
    rows=preflight(folder)
    col=bpy.data.collections.new('R13_06B_Armadura_actual');main.children.link(col)
    refs=bpy.data.collections.new('R13_06B_Referencias_ocultas');main.children.link(refs)
    for r in rows:
        old=next(o for o in objects if o.get('id_original')==r['id'])
        with np.load(folder/r['file'],allow_pickle=False) as d:v=d['vertices'];f=d['faces']
        c=(v.min(0)+v.max(0))/2
        mesh=bpy.data.meshes.new(r['name']+'_mesh');mesh.from_pydata((v-c).tolist(),[],f.tolist());mesh.update()
        ob=bpy.data.objects.new(r['name'],mesh);col.objects.link(ob);ob.parent=armroot;ob.matrix_parent_inverse=Matrix.Identity(4);ob.location=Vector(c.tolist())
        for mat in old.data.materials:mesh.materials.append(mat)
        ob.color=old.color;ob['id_original']=r['id'];ob['status']='Brazal R13.04B: referencia de posicion magnetica; no mover hasta definir ensamblaje' if r['id'] in ('P06_05','P06_06') else 'CANDIDATA: ajuste integral pendiente; coordenadas originales, sin cambios';ob['source_sha256']=r['sha256']
        for face in mesh.polygons:face.use_smooth=True
        if hasattr(mesh,'set_sharp_from_angle'):mesh.set_sharp_from_angle(angle=math.radians(25))
        for c0 in list(old.users_collection):c0.objects.unlink(old)
        refs.objects.link(old);old.name=old.name+'_REFERENCIA_ANTERIOR';old.hide_render=True;old.hide_set(True)
    refs.hide_render=True;refs.hide_viewport=True
    back=next(o for o in objects if o.get('id_original')=='P03_02');back.name='Espaldar_R12C20B_REFERENCIA_NO_R13_03A';back['status']='Referencia anterior: falta malla R13.03A; no imprimir ni certificar ajuste con ella.'
    yellow=next(o for o in objects if o.get('id_original')=='P05_04');yellow['status']='R12C20C: cavidad deformada; R13.07 pendiente; no imprimir.'
    guides=bpy.data.collections.new('R13_06B_GUIAS_IMANES_NOMINALES_NO_IMPRIMIR');main.children.link(guides);guides.hide_render=True
    def ring(name,c,n,r,color):
        c=Vector(c);n=Vector(n).normalized();u=Vector((1,0,0));u=(u-u.dot(n)*n).normalized();w=n.cross(u)
        vs=[tuple(c+r*(math.cos(i*math.tau/64)*u+math.sin(i*math.tau/64)*w)) for i in range(64)]+[tuple(c),tuple(c+3*n)]
        es=[(i,(i+1)%64) for i in range(64)]+[(64,65)]
        me=bpy.data.meshes.new(name);me.from_pydata(vs,es,[]);me.update();o=bpy.data.objects.new(name,me);guides.objects.link(o);o.parent=armroot;o.display_type='WIRE';o.show_in_front=True;o.color=color;o.hide_render=True;o['status']='GUIA NOMINAL, NO SOLIDO, NO EXPORTAR'
    for filename,key in [('R13_02D_Report.json','seats'),('R12C21A_Report.json','arm_proposed_seats')]:
        for s in json.loads((folder/filename).read_text(encoding='utf-8'))[key]:
            c=Vector(s['center']);n=Vector(s['normal']).normalized();floor=float(s['floor_mm']);mouth=float(s['mouth_mm']);name=s['name']
            ring('CUERPO_'+name,c,n,3,(.15,.8,.3,1));ring('CARA_IMAN_ARMADURA_'+name,c+n*(floor-2.7),-n,3,(.95,.55,.1,1));ring('BOCA_'+name,c+n*mouth,n,3.1,(.1,.6,1,1));ring('FONDO_'+name,c+n*floor,n,3.1,(.6,.3,.8,1))
    # R13.06C: existing body magnet outlines, plus hypothetical yellow alignment. No printable objects.
    guides.name='R13_06C_GUIAS_IMANES_NO_IMPRIMIR'
    for fn in ('R12C14_Report.json','R12C17B_Report.json'):
        for b in json.loads((folder/fn).read_text(encoding='utf-8'))['seats']:
            c=Vector(b['center']);n=Vector(b['normal']).normalized();name=b['name']
            internal=not name.startswith('arm_')
            ring('CUERPO_FONDO_REAL_'+name,c,n,3.1,(.1,.8,.35,1))
            ring('CUERPO_CARA_ACTIVA_'+name,c if internal else c+2.7*n,n,3,(.15,.85,.3,1))
            ring('CUERPO_EXTREMO_OPUESTO_'+name,c-2.7*n if internal else c,n,3,(.15,.85,.3,1))
    y=json.loads((folder/'R12C20C_Report.json').read_text(encoding='utf-8'))['magnetic']
    ring('AMARILLA_CARA_HIPOTETICA_NO_VALIDADA',y['hypothetical_yellow_face_mm'],y['candidate_axis'],2,(1,.3,.1,1))
    for fn in ('R13_06C_Auditoria.json','LEEME_R13_06C.md'):
        bpy.data.texts.new(fn).write((folder/fn).read_text(encoding='utf-8'))
    guides.hide_viewport=True
    root['assembly_revision']='R13.04E';root['assembly_status']='Estudio manual de brazos sueltos; no imprimir; espalda R12C20B de referencia';main.name='Capibara_R13_04E_Maestro_Brazos_Sueltos'
    bpy.data.texts.new('R13_04D_Report.json').write((folder/'R13_04D_Report.json').read_text(encoding='utf-8'))
    bpy.data.texts.new('LEEME_R13_04D.md').write((folder/'LEEME_R13_04D.md').read_text(encoding='utf-8'))
    bpy.data.texts.new('LEEME_R13_06B.md').write((folder/'LEEME_R13_06B.md').read_text(encoding='utf-8'))
    study=bpy.data.collections.new('R13_04D_Piezas_originales_posadas_NO_IMPRIMIR');main.children.link(study)
    for r in json.loads((folder/'R13_04D_Propuesta.json').read_text(encoding='utf-8')):
        with np.load(folder/r['file'],allow_pickle=False) as d:v=d['vertices'];f=d['faces']
        c=(v.min(0)+v.max(0))/2;name=r['group']+'_'+r['side']+'_'+r['source']
        me=bpy.data.meshes.new(name);me.from_pydata((v-c).tolist(),[],f.tolist());me.update()
        o=bpy.data.objects.new(name,me);study.objects.link(o);o.parent=armroot;o.location=Vector(c.tolist());o['status']='Estudio de pose, no imprimir; puede contener interferencias';o['source']=r['source'];o.color=(.65,.12,.15,1)
    study.hide_render=True;study.hide_viewport=True
    bpy.data.texts.new('R13_04D_Propuesta.json').write((folder/'R13_04D_Propuesta.json').read_text(encoding='utf-8'))
    bpy.context.view_layer.update()
    for o in bpy.context.selected_objects:o.select_set(False)
    root.select_set(True);bpy.context.view_layer.objects.active=root

    # R13.04E: originals at full size, separate pivots and no fusion.
    loose=bpy.data.collections.new('R13_04E_BRAZOS_SUELTOS_MOVER_A_MANO');main.children.link(loose)
    original_rows=json.loads((folder/'R13_04E_Distribucion.json').read_text(encoding='utf-8'))
    mats={}
    for key,colr in [('Hombrera',(.65,.10,.12,1)),('Alternativa',(.68,.38,.13,1)),('Brazal_original',(.34,.32,.52,1)),('Guante',(.36,.07,.10,1))]:
        mat=bpy.data.materials.new('04E_'+key);mat.diffuse_color=colr;mats[key]=mat
    for row in original_rows:
        with np.load(folder/'armadura_original'/(row['id']+'.npz'),allow_pickle=False) as dat:v=dat['vertices'].astype(np.float64);f=dat['faces']
        pivot=(v.min(0)+v.max(0))/2
        name=row['id']+'_'+row['group']+'_'+row['side']
        me=bpy.data.meshes.new(name+'_mesh');me.from_pydata((v-pivot).tolist(),[],f.tolist());me.update()
        o=bpy.data.objects.new(name,me);loose.objects.link(o);o.parent=armroot;o.matrix_parent_inverse=Matrix.Identity(4)
        T=Matrix(row['rotation']).to_4x4();T.translation=Vector(row['position_mm']);o.matrix_basis=T
        me.materials.append(mats[row['group']]);o.color=mats[row['group']].diffuse_color
        o['id_original']=row['id'];o['estado']='ORIGINAL 100%, SUELTA; pose de inspeccion no confirmada';o['R13_04E_editable']=True;o['source_center_mm']=pivot.tolist()
        assert len(me.polygons)==len(f)
    for o in col.objects:
        if o.get('id_original') in ('P06_05','P06_06'):o['R13_04E_editable']=True
    bpy.data.texts.new('LEEME_R13_04E.md').write((folder/'LEEME_R13_04E.md').read_text(encoding='utf-8'))
    bpy.context.view_layer.update()
    for o in bpy.context.selected_objects:o.select_set(False)
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':
                area.spaces.active.region_3d.view_location=Vector((0,0,35));area.spaces.active.region_3d.view_distance=350
                area.spaces.active.shading.color_type='MATERIAL'

    # R13.04F modular bench
    source=folder/"install_R13_04F.py"
    ns={"__name__":"r13_04f_install","__file__":str(source)}
    exec(compile(source.read_bytes(),str(source),"exec"),ns)
    ns["install"](folder,objects,armroot,main,root)
