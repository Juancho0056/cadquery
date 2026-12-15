"""R13.04S: localized fix - replace only the bad forearm with mirrored clean counterpart from the opposite arm."""
import bpy, numpy as np, json
from pathlib import Path
text=bpy.context.space_data.text if bpy.context.space_data and bpy.context.space_data.type=='TEXT_EDITOR' else None
folder=(Path(bpy.path.abspath(text.filepath)) if text and text.filepath else Path(__file__)).resolve().parent
src=folder/'setup_R13_04R.py';
exec(compile(src.read_bytes(),str(src),'exec'),{'__name__':'setup_r_for_s','__file__':str(src)})
# find the current right forearm placed by R and replace only that mesh
targets=[o for o in bpy.data.objects if o.type=='MESH' and o.name.startswith('Antebrazo_R13_04R_R')]
if not targets:
    targets=[o for o in bpy.data.objects if o.type=='MESH' and o.name.startswith('Antebrazo_R13_04J_R')]
assert targets, 'No se encontro el antebrazo derecho para actualizar.'
obj=targets[0]
with np.load(folder/'R13_04S_Antebrazo_R.npz',allow_pickle=False) as a:
    v=a['vertices']; f=a['faces']
inv=np.asarray(obj.matrix_basis.inverted(),dtype=float)
local=(np.c_[v,np.ones(len(v))]@inv.T)[:,:3]
me=bpy.data.meshes.new('Antebrazo_R13_04S_R_mesh'); me.from_pydata(local.tolist(),[],f.tolist()); me.update()
for mat in obj.data.materials: me.materials.append(mat)
for poly in me.polygons: poly.use_smooth=True
obj.data=me; obj.name='Antebrazo_R13_04S_R'; obj['assembly_revision']='R13.04S'; obj['status']='Correccion localizada del brazo derecho para revision visual'
for fn in ('R13_04S_Informe.json','00_ABRIR_R13_04S.md'):
    bpy.data.texts.new(fn).write((folder/fn).read_text(encoding='utf-8'))
bpy.context.view_layer.update(); print('R13.04S: antebrazo derecho sustituido por espejo del izquierdo sano.')
