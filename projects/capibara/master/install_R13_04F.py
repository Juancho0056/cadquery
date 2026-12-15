"""Install independent modular wrist candidates after the existing 04E integration."""
import bpy,numpy as np,json
from mathutils import Matrix,Vector

def install(folder,objects,armroot,main,root):
    originals=bpy.data.collections.get('R13_04E_BRAZOS_SUELTOS_MOVER_A_MANO')
    originals.hide_viewport=True; originals.hide_render=True
    col=bpy.data.collections.new('R13_04J_BRAZOS_MONTADOS_INDEPENDIENTES');main.children.link(col)
    mats={}
    for role,c in [('Rojo',(.65,.10,.12,1)),('Dorado',(.76,.48,.12,1)),('Referencia',(.3,.32,.38,1))]:
        m=bpy.data.materials.new('R13_04F_'+role);m.diffuse_color=c;mats[role]=m
    def add(name,v,f,loc,ident,role):
        me=bpy.data.meshes.new(name+'_mesh');me.from_pydata(v.tolist(),[],f.tolist());me.update()
        o=bpy.data.objects.new(name,me);col.objects.link(o);o.parent=armroot;o.matrix_parent_inverse=Matrix.Identity(4);o.location=Vector(loc);me.materials.append(mats[role]);o.color=mats[role].diffuse_color
        o['id_original']=ident;o['R13_04F_editable']=True;o['status']='CANDIDATO: pose de banco; confirmar montaje sobre el cuerpo antes de imprimir';return o
    for side,sign,i_sh,i_mid,i_fore,i_hand in [('L',-1,2,5,4,7),('R',1,1,6,3,8)]:
        ident='P06_%02d'%i_mid
        mount=bpy.data.collections['R13_06B_Armadura_actual']
        o=next(ob for ob in mount.objects if ob.get('id_original')==ident)
        ref=bpy.data.collections.get('R13_04J_REFERENCIA_BRAZAL_OCULTA')
        if ref is None:
            ref=bpy.data.collections.new('R13_04J_REFERENCIA_BRAZAL_OCULTA');main.children.link(ref);ref.hide_viewport=True;ref.hide_render=True
        ref.objects.link(o);mount.objects.unlink(o)
        o.name='Union_R13_04B_original_'+side
        for role,idx,color in [('Hombrera',i_sh,'Rojo'),('Union',i_mid,'Dorado'),('Antebrazo',i_fore,'Rojo'),('Mano',i_hand,'Rojo')]:
            fn=('R13_04J2_'+role+'_'+side+'.npz') if role!='Mano' else ('R13_04J_Mano_'+side+'.npz')
            with np.load(folder/fn,allow_pickle=False) as d:v=d['vertices'].astype(float);f=d['faces']
            center=(v.min(0)+v.max(0))/2
            o=add(role+'_R13_04J_'+side,v-center,f,center,'P06_%02d'%idx,color)
            o['status']='CANDIDATO: montaje magnetico completo, confirmar laminado y ajuste fisico';o['magnet']='6 x 2.7 mm; asiento nominal 6.2 mm';o['assembly_revision']='R13.04J'
    # All original accessory objects remain in the master. Display their exact copies in an optional inventory.
    acc=bpy.data.collections.new('R13_04F_ACCESORIOS_P04_REFERENCIA_NO_IMPRIMIR');main.children.link(acc)
    for i in range(1,15):
        ident='P04_%02d'%i
        with np.load(folder/'armadura_original'/(ident+'.npz'),allow_pickle=False) as d:v=d['vertices'].astype(float);f=d['faces']
        v-=(v.min(0)+v.max(0))/2;me=bpy.data.meshes.new(ident+'_original');me.from_pydata(v.tolist(),[],f.tolist());me.update();o=bpy.data.objects.new(ident+'_Referencia',me);acc.objects.link(o);o.parent=armroot;o.location=Vector(((-3+i%7)*60,95,20+60*(i//7)));me.materials.append(mats['Referencia']);o['id_original']=ident;o['status']='Original sin modificación; conexión no identificada'
    acc.hide_viewport=True;acc.hide_render=True
    root['assembly_revision']='R13.04J';root['assembly_status']='Ocho piezas magneticas candidatas; revisar laminado y montaje fisico';main.name='Capibara_R13_04J_Maestro_Magnetico'
    bpy.data.texts.new('LEEME_R13_04J.md').write((folder/'LEEME_R13_04J.md').read_text(encoding='utf-8'))
    bpy.context.view_layer.update()
    for o in bpy.context.selected_objects:o.select_set(False)
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':
                area.spaces.active.region_3d.view_location=Vector((0,0,48));area.spaces.active.region_3d.view_distance=350;area.spaces.active.shading.color_type='MATERIAL'
