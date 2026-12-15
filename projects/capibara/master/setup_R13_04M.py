"""Load L master and apply reversible surface-only refinement on all eight arm parts."""
import bpy, numpy as np, json
from pathlib import Path
from mathutils import Vector
text=bpy.context.space_data.text if bpy.context.space_data and bpy.context.space_data.type=='TEXT_EDITOR' else None
folder=(Path(bpy.path.abspath(text.filepath)) if text and text.filepath else Path(__file__)).resolve().parent
src=folder/'setup_R13_04L.py'
old=set(bpy.data.objects)
exec(compile(src.read_bytes(),str(src),'exec'),{'__name__':'setup_r1304l_for_m','__file__':str(src)})
col=bpy.data.collections['R13_04J_BRAZOS_MONTADOS_INDEPENDIENTES']
parts=[o for o in col.objects if o not in old and o.type=='MESH']
assert len(parts)==8
report=json.loads((folder/'R13_04M_Informe_superficies.json').read_text(encoding='utf-8'))
for row in report:
 role,side=row['role'],row['side'];o=next(o for o in parts if o.name.startswith(role+'_R13_04J_'+side))
 with np.load(folder/row['source'],allow_pickle=False) as a,np.load(folder/row['file'],allow_pickle=False) as b:
  v=a['vertices'];w=b['vertices'];f=a['faces'];assert np.array_equal(f,b['faces']) and len(v)==len(o.data.vertices)
 # L may have moved shoulder pivot; apply delta in object's local basis, not an absolute center.
 inverse=np.asarray(o.matrix_basis.to_3x3().inverted(),dtype=float)
 delta=(w-v)@inverse.T
 basis=np.empty(len(v)*3,dtype=np.float32);o.data.vertices.foreach_get('co',basis)
 key=o.shape_key_add(name='R13_04M_Refinado_local',from_mix=False)
 key.data.foreach_set('co',(basis.reshape(-1,3)+delta).astype(np.float32).ravel());key.value=1.0
 # Smooth viewport only; physical triangles already modified via Shape Key.
 for poly in o.data.polygons: poly.use_smooth=True
 o['assembly_revision']='R13.04M';o['status']='Refinado reversible; pose e imanes originales J/L; hombrera pendiente de reubicar imán. No imprimir definitivo.'
 o.data.update()
for fn in ('R13_04M_Informe_superficies.json','R13_04M_Informe_impresion.json','LEEME_R13_04M.md'):
 bpy.data.texts.new(fn).write((folder/fn).read_text(encoding='utf-8'))
bpy.context.view_layer.update()
print('R13.04M: ocho piezas refinadas con Shape Key reversible. Imán hombrera pendiente de pose física. Guías L conservadas.')
