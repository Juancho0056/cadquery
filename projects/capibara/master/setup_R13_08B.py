"""Ejecutar desde Text Editor de Blender en una escena nueva. Maestro J + ajuste local reversible del casco y la máscara."""
import bpy, json, numpy as np
from pathlib import Path
text=bpy.context.space_data.text if bpy.context.space_data and bpy.context.space_data.type=='TEXT_EDITOR' else None
folder=(Path(bpy.path.abspath(text.filepath)) if text and text.filepath else Path(__file__)).resolve().parent
src=folder/'setup_master.py'; ns={'__name__':'master_r1308b','__file__':str(src)}
old=set(bpy.data.objects)
exec(compile(src.read_bytes(),str(src),'exec'),ns)
root=ns['run']()
new=[ob for ob in bpy.data.objects if ob not in old]
for ident,name,prior,file in [
 ('P01_01','R13_08B_Ajuste_cabeza','R12C19J4_Ajuste_lengueta_y_borde','R13_08B_Casco_candidato.npz'),
 ('P01_02','R13_08B_Ajuste_casco','R12C19J3_Ajuste_borde_mascara','R13_08B_Mascara_candidata.npz')]:
    matches=[ob for ob in new if ob.get('id_original')==ident and ob.type=='MESH' and ob.data.shape_keys and prior in ob.data.shape_keys.key_blocks]
    if len(matches)!=1: raise RuntimeError(f'{ident}: se esperaba exactamente un objeto con Shape Key {prior}; encontrados {len(matches)}')
    ob=matches[0]
    with np.load(folder/file,allow_pickle=False) as d:
        v=d['vertices']; f=d['faces']
    if len(v)!=len(ob.data.vertices) or not np.isfinite(v).all(): raise RuntimeError('Topología o coordenadas inesperadas: '+ident)
    key=ob.shape_key_add(name=name,from_mix=False);key.relative_key=ob.data.shape_keys.key_blocks[prior]
    coords=(v-np.asarray(ob['source_center_mm'])).astype(np.float32).ravel();key.data.foreach_set('co',coords);key.value=1.0;ob.data.update()
    ob['status']='R13.08B: ajuste local reversible; sin nuevos alojamientos; no imprimir todavía'
for name in ['R13_08B_Report.json','R13_08B_Casco_Report.json']:
    bpy.data.texts.new(name).write((folder/name).read_text(encoding='utf-8'))
root['assembly_revision']='R13.08B';root['assembly_status']='Casco y máscara: corrección local candidata. Imanes pendientes. NO imprimir.'
bpy.context.view_layer.update()
print('R13.08B cargada; verificar casco y máscara y guardar .blend. Shape Keys R13_08B reversibles.')
