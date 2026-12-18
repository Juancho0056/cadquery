"""CAD40 full assembly preview: structural pads, original independent lateral discs."""
from pathlib import Path
import sys,json
import numpy as np

def main():
    import bpy
    from mathutils import Vector
    text=bpy.context.space_data.text if bpy.context.space_data and bpy.context.space_data.type=='TEXT_EDITOR' else None
    path=Path(bpy.path.abspath(text.filepath)).resolve() if text and text.filepath else Path(__file__).resolve()
    sys.path.insert(0,str(path.parent))
    from cad07_body_reference import body,armor,npz
    project=path.parent.parent;folder=project/'generated'/'CAD34'
    if not (folder/'manifest.json').exists():raise RuntimeError('Ejecutar build_head_assembly_CAD34.py en PowerShell primero.')
    manifest=json.loads((folder/'manifest.json').read_text(encoding='utf-8'))
    if manifest['revision']!='CAD34' or manifest.get('back_revision')!='CAD25' or manifest.get('chest_revision')!='CAD22' or manifest.get('left_revision')!='CAD13' or manifest.get('right_revision')!='CAD14':raise ValueError('Wrong manifest')
    new_folder=project/'generated'/'CAD40'
    if not (new_folder/'head_candidate.json').exists():new_folder=project/'generated'/'CAD40_preview'
    report_path=new_folder/'head_candidate.json'
    if not report_path.is_file():
        raise RuntimeError('CAD40 no generado. Ejecutar build_head_assembly_CAD40.py --preview. Si no hay anclajes validos, revisar CAD40_structural_audit.json y abrir CAD34 como referencia.')
    report=json.loads(report_path.read_text(encoding='utf-8'))
    if report.get('revision')!='CAD40' or report.get('baseline')!='CAD34' or set(report.get('assets',{}))!={'Casco_CAD40','Mascara_CAD40'} or not report.get('original_discs_preserved'):
        raise ValueError('Invalid CAD40 candidate')
    refs=body(project/'master');originals=armor(project/'master')
    candidates={n:npz((project/'generated'/('CAD13' if k=='glove' else 'CAD12'))/(n+'.npz'),manifest['assets'][n]['sha256']) for k,n in manifest['left_assets'].items()}
    candidates.update({n:npz(project/'generated'/'CAD14'/(n+'.npz'),manifest['assets'][n]['sha256']) for n in manifest['right_assets'].values()})
    n=manifest['chest_asset'];chest_path=project/'generated'/'CAD22'/(n+'.npz');candidates[n]=npz(chest_path,manifest['assets'][n]['sha256'])
    with np.load(chest_path,allow_pickle=False) as data:chest_materials=data['materials']
    if len(chest_materials)!=len(candidates[n][1]) or not np.isin(chest_materials,[0,1,2]).all():raise ValueError('Invalid chest material indices')
    n=manifest['back_asset'];back_path=project/'generated'/'CAD25'/(n+'.npz');candidates[n]=npz(back_path,manifest['assets'][n]['sha256'])
    with np.load(back_path,allow_pickle=False) as data:back_materials=data['materials']
    if len(back_materials)!=len(candidates[n][1]) or not np.isin(back_materials,[0,1]).all():raise ValueError('Invalid back material indices')
    fins={n:npz(project/'generated'/'CAD25'/(n+'.npz'),manifest['assets'][n]['sha256']) for n in manifest['fin_assets'].values()}
    candidates.update(fins)
    fin_materials={}
    for n in fins:
        with np.load(project/'generated'/'CAD25'/(n+'.npz'),allow_pickle=False) as data:fm=data['materials']
        if len(fm)!=len(fins[n][1]) or not np.isin(fm,[0,1]).all():raise ValueError('Invalid fin material indices')
        fin_materials[n]=fm
    caps={n:npz(project/'generated'/'CAD25'/(n+'.npz'),manifest['assets'][n]['sha256']) for n in manifest['cap_assets'].values()}
    candidates.update(caps)
    belt_name=manifest['belt_asset'];yellow_name=manifest['yellow_asset']
    lower=project/'generated'/'CAD30'
    for n in (belt_name,yellow_name):candidates[n]=npz(lower/(n+'.npz'),manifest['assets'][n]['sha256'])
    boot_names=manifest['boot_assets'];boot_name=boot_names['L']
    if set(boot_names)!={'L','R'}:raise ValueError('Expected two boots')
    platform_folder=project/'generated'/'CAD33'
    for n in boot_names.values():candidates[n]=npz(platform_folder/(n+'.npz'),manifest['assets'][n]['sha256'])
    platform_name=manifest['platform_asset'];cover_name=manifest['cover_asset']
    candidates[platform_name]=npz(platform_folder/(platform_name+'.npz'),manifest['assets'][platform_name]['sha256'])
    with np.load(platform_folder/(platform_name+'.npz'),allow_pickle=False) as data:platform_materials=data['materials']
    if len(platform_materials)!=len(candidates[platform_name][1]) or not np.isin(platform_materials,[0,1,2]).all():raise ValueError('Invalid platform materials')
    cv,cf=npz(platform_folder/(cover_name+'.npz'),manifest['assets'][cover_name]['sha256']);candidates[cover_name]=(cv,cf)
    cover_names=[]
    for side,pos in manifest['cover_positions_mm'].items():
        n='Tapa_'+side+'_CAD33';cover_names.append(n);candidates[n]=(cv+np.asarray(pos),cf)
    platform_names={platform_name,cover_name,*cover_names}
    head_folder=project/'generated'/'CAD32'
    baseline_head=manifest['head_assets']
    head={**baseline_head,'helmet':'Casco_CAD40','mask':'Mascara_CAD40'}
    head_names=set(head.values())
    for role,n in head.items():
        if role in ('helmet','mask'):
            candidates[n]=npz(new_folder/(n+'.npz'),report['assets'][n]['sha256'])
        else:
            candidates[n]=npz(head_folder/(n+'.npz'),manifest['assets'][n]['sha256'])
    for role in ('helmet','mask'):
        n=baseline_head[role]
        originals[n]=npz((folder if role=='helmet' else head_folder)/(n+'.npz'),manifest['assets'][n]['sha256'])
    oldhelmet='Casco_CAD32'
    originals[oldhelmet]=npz(head_folder/(oldhelmet+'.npz'),manifest['assets'][oldhelmet]['sha256'])
    with np.load(new_folder/(head['mask']+'.npz'),allow_pickle=False) as data:mask_materials=data['materials']
    with np.load(head_folder/(baseline_head['mask']+'.npz'),allow_pickle=False) as data:baseline_mask_materials=data['materials']
    if len(mask_materials)!=len(candidates[head['mask']][1]) or not np.isin(mask_materials,[0,1]).all():raise ValueError('Invalid CAD40 mask labels')
    if len(baseline_mask_materials)!=len(originals[baseline_head['mask']][1]) or not np.isin(baseline_mask_materials,[0,1]).all():raise ValueError('Invalid CAD34 mask labels')
    head_refs=manifest['head_references']
    for n in head_refs.values():originals[n]=npz(head_folder/(n+'.npz'),manifest['assets'][n]['sha256'])
    oldboot='Bota_L_CAD29';originals[oldboot]=npz(project/'generated'/'CAD29'/(oldboot+'.npz'),manifest['assets'][oldboot]['sha256'])
    with np.load(project/'generated'/'CAD29'/(oldboot+'.npz'),allow_pickle=False) as data:oldboot_materials=data['materials']
    with np.load(lower/(belt_name+'.npz'),allow_pickle=False) as data:belt_materials=data['materials']
    if len(belt_materials)!=len(candidates[belt_name][1]) or not np.isin(belt_materials,[0,1]).all():raise ValueError('Invalid belt labels')
    originals['Original_Cinturon']=npz(project/'master'/'Correa_ensamblaje.npz','caebca602420338e059db84f6de57dc700243b0143c74c24f9fa957e8ab67e35')
    v,f=npz(project/'master'/'R12C20C_Amarilla.npz','d369c47509555c3c0ddef4113306d8365b71cd4c3b5393058ba00b9788f0145c')
    originals['Original_Amarilla']=(v@np.array([[-1.,0,0],[0,5.095003225031222e-08,-.9999999999999989],[0,-.9999999999999993,-5.0950032012927966e-08]]).T+np.array([197.676513671875,41.05842539163348,196.71033885004857]),f)
    originals['Original_Bota_L']=npz(project/'master'/'Bota_L_ensamblaje.npz','4baf270ffbbed4f1629b0ac07983fb9e0f3f0bd6e886f609b4638957686824fa')
    originals['Original_Bota_R']=npz(project/'master'/'Bota_R_ensamblaje.npz','be3cde2c9fbfd9f995edb6e3f538b31edef08eb80241349e86b8f31a884a18bc')
    v,f=npz(project/'master'/'R12C20B_Espalda.npz','86d0c2e17f24b6e6c37928c0698e8e320d159845a50e74fe4034caf8f906e2e8')
    R=np.array([[1,0,0],[0,.10777004414121778,.9941758484220988],[0,-.9941758484220988,.107770044141218]])
    originals['Original_Espaldar']=(v@R.T+np.array([-124.95381164550781,.6377286067000476,235.9921224052809]),f)
    originals['Original_Pechera']=npz(project/'master'/'R13_02D_Pechera.npz','a2021665b9bf2639012e1a99ed982e4ff08426d1a93af1194c7b2cc12197be1c')
    def material(name,color,metal=0):
        m=bpy.data.materials.new('CAD40 '+name);m.diffuse_color=(*color,1);m.use_nodes=True
        bs=m.node_tree.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=m.diffuse_color;bs.inputs['Metallic'].default_value=metal;bs.inputs['Roughness'].default_value=.43
        return m
    skin=material('cuerpo',(.52,.31,.15));nose=material('nariz',(.15,.075,.045));eyes=material('ojos',(.035,.022,.015))
    red=material('rojo',(.55,.045,.065),.12);gold=material('amarillo',(.78,.42,.055),.25)
    blue=material('reactor azul',(.02,.48,.85),.15);white=material('visor blanco',(.93,.96,1.),.05)
    charcoal=material('base grafito',(.055,.064,.08),.1)
    meshes={}
    for group in (refs,originals,candidates):
        for n,(v,f) in group.items():
            me=bpy.data.meshes.new(n);me.from_pydata(v.tolist(),[],f.tolist());me.update()
            mat=(eyes if n.startswith('Eye') else nose if n=='Nose_mouth' else skin) if n in refs else gold if 'Union' in n or n in (yellow_name,'Original_Amarilla',head['mask'],baseline_head['mask'],head['discL'],head['discR'],head_refs['mask']) else red
            me.materials.append(charcoal if n==platform_name else mat)
            if n==platform_name:
                me.materials.append(red);me.materials.append(blue)
                for poly in me.polygons:poly.material_index=int(platform_materials[poly.index])
            if n in (head['mask'],baseline_head['mask']):
                me.materials.append(white)
                labels=mask_materials if n==head['mask'] else baseline_mask_materials
                for poly in me.polygons:poly.material_index=int(labels[poly.index])
            if n==manifest['chest_asset']:
                me.materials.append(gold);me.materials.append(blue)
                for poly in me.polygons:poly.material_index=int(chest_materials[poly.index])
            if n==manifest['back_asset']:
                me.materials.append(gold)
                for poly in me.polygons:poly.material_index=int(back_materials[poly.index])
            if n==belt_name:
                me.materials.append(gold)
                for poly in me.polygons:poly.material_index=int(belt_materials[poly.index])
            if n==oldboot:
                me.materials.append(gold)
                for poly in me.polygons:poly.material_index=int(oldboot_materials[poly.index])
            if n in fins:
                me.materials.append(gold)
                for poly in me.polygons:poly.material_index=int(fin_materials[n][poly.index])
            for poly in me.polygons:poly.use_smooth=n not in candidates or n==belt_name or n in boot_names.values() or n in head_names
            if n==belt_name:
                me.set_sharp_from_angle(angle=.5585053606381855)
            if n in head_names:
                me.set_sharp_from_angle(angle=.3839724354387525)
            meshes[n]=me
    scenes=[]
    # Absolute world coordinates are preserved, even in detail views.
    for name,direction,center,scale,mode in [
        ('Plataforma_completa',(.65,-1,.22),(0,0,48),180,'platform_full'),
        ('Plataforma_frontal',(0,-1,.08),(0,0,48),180,'platform_full'),
        ('Plataforma_aislada',(.6,-1,1.4),(0,0,-19),118,'platform_only'),
        ('Plataforma_y_botas',(.5,-1,.85),(0,0,-7),118,'platform_boots'),
        ('Suelas_asientos',(0,0,-1),(0,0,-8),90,'boot_pair_only'),
        ('Tapa_iman_aislada',(.65,-1,1),(0,0,0),14,'platform_cover'),
        ('Casco_posterior_CAD40',(0,1,.08),(0,0,88),78,'helmet_only'),
        ('Comparacion_CAD34',(.65,-1,.25),(0,0,85),82,'baseline_head'),
        ('Casco_posterior_CAD32',(0,1,.08),(0,0,88),78,'oldhelmet_only'),
        ('Casco_frontal_con_aletas',(0,-1,.08),(0,0,55),155,'head_fins'),
        ('Discos_aislados',(1,0,.08),(0,1.4,80),70,'discs_only'),
        ('Casco_montado',(0,-1,.08),(0,0,55),155,'head_closed'),
        ('Casco_sin_mascara',(0,-1,.08),(0,0,55),155,'head_open'),
        ('Casco_con_aletas',(0,1,.12),(0,0,55),155,'head_fins'),
        ('Casco_perfil',(1,0,.05),(0,0,85),82,'head_closed'),
        ('Casco_detalle',(.65,-1,.25),(0,0,85),82,'head_closed'),
        ('Casco_aislado',(.65,-1,.25),(0,0,85),82,'helmet_only'),
        ('Casco_interior',(0,-1,-.25),(0,0,85),82,'helmet_only'),
        ('Mascara_aislada',(0,-1,.1),(0,-26,84),63,'mask_only'),
        ('Mascara_interior',(0,1,.1),(0,-26,84),63,'mask_only'),
        ('Mascara_separada',(.8,-1,.15),(0,-15,85),105,'head_exploded'),
        ('Casco_original',(.65,-1,.25),(0,0,85),82,'head_original'),
        ('Cuerpo_completo',(0,-1,.08),(0,0,55),155,'solid'),
        ('Inferior_desde_abajo',(0,0,-1),(0,0,14),95,'lower'),
        ('Inferior_original_desde_abajo',(0,0,-1),(0,0,14),95,'lower_original'),
        ('Cinturon_perfil',(1,0,.03),(0,0,26),100,'lower'),
        ('Amarilla_original',(0,1,.1),(0,33,27),25,'yellow_original'),
        ('Conjunto_sin_aletas',(0,1,.08),(0,0,55),155,'caps'),
        ('Botas_montadas',(0,-1,.1),(0,0,10),90,'boot_compare'),
        ('Botas_inferior',(0,0,-1),(0,0,-8),90,'boot_pair_only'),
        ('Bota_CAD29_descartada',(-.6,-1,.45),(-17,0,-4),54,'oldboot_only'),
        ('Bota_R_aislada',(.6,-1,.45),(17,0,-4),54,'boot_right_only'),
        ('Bota_L_aislada',(-.6,-1,.45),(-17,0,-4),54,'boot_only'),
        ('Bota_L_interior',(0,0,1),(-17,0,-4),54,'boot_only'),
        ('Bota_L_original',(-.6,-1,.45),(-17,0,-4),54,'boot_original'),
        ('Bota_L_acople',(-1,-.7,.4),(-16,0,2),58,'boot_fit'),
        ('Cinturon_frontal',(0,-1,.12),(0,0,20),92,'lower'),
        ('Cinturon_posterior',(0,1,.1),(0,0,20),92,'lower'),
        ('Cinturon_con_botas_originales',(0,-1,.1),(0,0,15),105,'boots_reference'),
        ('Cinturon_aislado',(.65,-1,.35),(0,0,20),92,'lower_only'),
        ('Cinturon_original',(.65,-1,.35),(0,0,20),92,'lower_original'),
        ('Amarilla_aislada',(0,1,.1),(0,33,27),25,'yellow_only'),
        ('Pechera_frontal',(0,-1,0),(0,-25,42),77,'solid'),
        ('Pechera_acople',(0,1,.15),(0,-28,44),60,'wire'),
        ('Pechera_interior',(0,1,.15),(0,-25,42),77,'chest_only'),
        ('Pechera_original',(0,-1,0),(0,-25,42),77,'chest_original'),
        ('Cuerpo_posterior',(0,1,.08),(0,0,55),155,'caps'),
        ('Anclajes_descubiertos',(0,1,.08),(0,0,55),155,'solid'),
        ('Tapas_aisladas',(0,1,0),(0,35,64),65,'caps_only'),
        ('Aletas_montadas',(0,1,.08),(0,0,55),155,'fins'),
        ('Aletas_frontal',(0,-1,.08),(0,0,55),155,'fins'),
        ('Aletas_perfil',(1,0,.05),(0,0,55),155,'fins'),
        ('Aletas_oblicua',(.65,1,.18),(0,0,65),155,'fins'),
        ('Anclajes',(0,1,0),(0,35,62),77,'back_only'),
        ('Aletas_aisladas',(0,1,0),(0,40,80),100,'fins_only'),
        ('Pechera_aislada',(0,-1,0),(0,-28,42),77,'chest_only'),
        ('Pechera_oblicua',(0.65,-1,.18),(0,-28,42),77,'chest_only'),
        ('Espaldar_exterior',(0,1,0),(0,30,54),85,'back_only'),
        ('Espaldar_interior',(0,-1,.1),(0,30,54),85,'back_only'),
        ('Espaldar_oblicuo',(.65,1,.18),(0,30,54),85,'back_only'),
        ('Espaldar_original',(0,1,0),(0,30,54),85,'back_original'),
        ('Torso_tres_cuartos',(1,1,.15),(0,0,53),150,'solid'),
        ('Brazo_derecho',(1,-.75,.2),(44,0,42),77,'solid'),
        ('Acople_derecho',(-1,0,.45),(44,0,48),60,'wire'),
        ('Detalle_exterior',(-1,-.75,.2),(-44,0,48),67,'solid'),
        ('Acople_interno',(1,0,.45),(-44,0,48),60,'wire'),
        ('Piezas_solas',(1,0,.45),(-44,0,48),55,'none'),
        ('Lateral_negativo',(0,-1,.05),(-44,0,43),58,'none'),
        ('Lateral_positivo',(0,1,.05),(-44,0,43),58,'none'),
        ('Hombrera_exterior',(-1,-.75,.3),(-41,0,64),45,'none'),
        ('Hombrera_interior',(1,0,-.3),(-41,0,64),45,'none'),
        ('Apoyo_lateral',(0,-1,.35),(-32,0,61),49,'solid'),
        ('Apoyo_superior',(-1,-.65,.7),(-32,0,61),49,'solid'),
        ('Apoyo_perfil',(0,1,0),(-34,0,64),45,'solid'),
        ('Apoyo_dorsal',(0,-1,0),(-34,0,64),45,'solid'),
        ('Paneles_frontal',(-1,0,.05),(-43,0,49),67,'none'),
        ('Paneles_oblicua',(-1,-.75,.25),(-43,0,49),67,'none'),
        ('Guante_exterior',(-1,-.75,.2),(-49,0,19),43,'none'),
        ('Guante_interior',(1,.7,.3),(-49,0,19),43,'none'),
        ('Guante_original',(-1,-.75,.2),(-49,0,19),43,'original'),
        ('Original_izquierdo_montado',(-1,-.75,.2),(-44,0,48),67,'original')]:
        scene=bpy.data.scenes.new('CAD40_'+name);scene.unit_settings.system='METRIC';scene.unit_settings.scale_length=.001
        scene.render.engine='BLENDER_EEVEE';scene.render.resolution_x=1400;scene.render.resolution_y=1050;scene.render.resolution_percentage=100
        scene.world=bpy.data.worlds.new(scene.name+'_World');scene.world.use_nodes=True
        bg=scene.world.node_tree.nodes.get('Background');bg.inputs[0].default_value=(.12,.12,.12,1);bg.inputs[1].default_value=.6
        for title in ('CUERPO_ORIGINAL','ARMADURA_ORIGINAL','ARMADURA_CAD'):
            col=bpy.data.collections.new(scene.name+'_'+title);scene.collection.children.link(col)
        bcol,ocol,ccol=list(scene.collection.children)
        def put(n,col,reference):
            ob=bpy.data.objects.new(n,meshes[n]);col.objects.link(ob)
            ob['role']='Reference original, nominal pose' if reference else 'CAD candidate'
            if reference:
                ob.hide_select=True;ob.lock_location=(True,)*3;ob.lock_rotation=(True,)*3;ob.lock_scale=(True,)*3
            return ob
        if mode not in ('none','chest_only','chest_original','back_only','back_original','fins_only','caps_only','lower_only','lower_original','yellow_only','yellow_original','boot_only','boot_original','boot_pair_only','oldboot_only','boot_right_only','helmet_only','mask_only','head_original','head_exploded','discs_only','baseline_head','platform_only','platform_boots','platform_cover','oldhelmet_only'):
            for n in refs:
                ob=put(n,bcol,True)
                if n=='Waist_key':
                    # Scenes are constructed before activation. Object-level visibility
                    # does not depend on the currently active ViewLayer.
                    ob.hide_viewport=True
                    ob.hide_render=True
                if mode=='wire':ob.display_type='WIRE';ob.hide_render=True
        if mode=='oldhelmet_only':put(oldhelmet,ocol,True)
        elif mode=='platform_only':put(platform_name,ccol,False)
        elif mode=='platform_cover':put(cover_name,ccol,False)
        elif mode=='platform_boots':
            for n in [platform_name,*boot_names.values(),*cover_names]:put(n,ccol,False)
        elif mode=='baseline_head':
            for n in baseline_head.values():put(n,ocol,True)
        elif mode=='discs_only':
            for k in ('discL','discR'):put(head[k],ccol,False)
        elif mode=='helmet_only':
            for k in ('helmet','discL','discR'):put(head[k],ccol,False)
        elif mode=='mask_only':put(head['mask'],ccol,False)
        elif mode=='head_original':
            for n in head_refs.values():put(n,ocol,True)
        elif mode=='head_exploded':
            for k in ('helmet','discL','discR'):put(head[k],ccol,False)
            mask=put(head['mask'],ccol,False);mask.location.y=-30;mask['visual_offset_mm']=-30
        elif mode=='boot_pair_only':
            for n in boot_names.values():put(n,ccol,False)
        elif mode=='oldboot_only':put(oldboot,ocol,True)
        elif mode=='boot_right_only':put(boot_names['R'],ccol,False)
        elif mode=='boot_only':put(boot_name,ccol,False)
        elif mode=='boot_original':put('Original_Bota_L',ocol,True)
        elif mode=='boot_fit':put(boot_name,ccol,False);put(belt_name,ccol,False)
        elif mode=='lower_only':put(belt_name,ccol,False);put(yellow_name,ccol,False)
        elif mode=='yellow_original':put('Original_Amarilla',ocol,True)
        elif mode=='yellow_only':put(yellow_name,ccol,False)
        elif mode=='lower_original':put('Original_Cinturon',ocol,True);put('Original_Amarilla',ocol,True)
        elif mode=='caps_only':
            for n in caps:put(n,ccol,False)
        elif mode=='fins_only':
            for n in fins:put(n,ccol,False)
        elif mode=='back_only':put(manifest['back_asset'],ccol,False)
        elif mode=='back_original':put('Original_Espaldar',ocol,True)
        elif mode=='chest_only':put(manifest['chest_asset'],ccol,False)
        elif mode=='chest_original':put('Original_Pechera',ocol,True)
        elif mode=='original':
            for n in originals:
                if n not in (oldboot,oldhelmet) and n not in head_refs.values() and n not in baseline_head.values():put(n,ocol,True)
        else:
            if mode=='boots_reference':
                for n in ('Original_Bota_L','Original_Bota_R'):put(n,ocol,True)
            for n in candidates:
                if n in boot_names.values() and mode=='boots_reference':continue
                if n in platform_names and (mode!='platform_full' or n==cover_name):continue
                if n in head_names and mode not in ('head_closed','head_open','head_fins','fins','platform_full'):continue
                if n==head['mask'] and mode=='head_open':continue
                if n in fins and mode not in ('fins','head_fins','platform_full'):continue
                if n in caps and mode not in ('caps','head_closed','head_open'):continue
                put(n,ccol,False)
        center=Vector(center);forward=Vector(direction).normalized();rot=(-forward).to_track_quat('-Z','Y')
        right=rot@Vector((1,0,0));up=rot@Vector((0,1,0))
        cd=bpy.data.cameras.new(scene.name+'_Camera');cam=bpy.data.objects.new(scene.name+'_Camera',cd);scene.collection.objects.link(cam)
        cam.location=center+forward*220;cam.rotation_euler=rot.to_euler();cd.type='ORTHO';cd.ortho_scale=scale;cd.clip_end=700;scene.camera=cam
        for light,pos,energy,size in [('Key',forward*80+up*65-right*40,450000,80),('Fill',forward*60+right*65,220000,65),('Rim',-forward*45+up*50,280000,55)]:
            ld=bpy.data.lights.new(light,'AREA');ld.energy=energy;ld.shape='DISK';ld.size=size
            ob=bpy.data.objects.new(light,ld);scene.collection.objects.link(ob);ob.location=center+pos;ob.rotation_euler=(center-ob.location).to_track_quat('-Z','Y').to_euler()
        scene['status']='CAD40 closed-position structural candidate; raised position pending; original CAD34 discs; no print approval';scene['sampled_removal']=json.dumps(report.get('removal',{}));scenes.append(scene)
    if bpy.context.window:
        bpy.context.window.scene=next(s for s in scenes if s.name.startswith('CAD40_Plataforma_completa'))
        for area in bpy.context.screen.areas:
            if area.type=='VIEW_3D':area.spaces.active.region_3d.view_perspective='CAMERA';area.spaces.active.overlay.show_overlays=False;area.spaces.active.shading.type='SOLID';area.spaces.active.shading.color_type='MATERIAL'
    print('CAD40: casco y mascara sin tubos, discos en pose CAD34, resto intacto. Sin aprobacion de impresion.')
if __name__=='__main__':main()
