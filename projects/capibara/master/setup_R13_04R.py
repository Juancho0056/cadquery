"""R13.04R: repair shoulders and forearms only; keep P assembly pose and M hands/unions."""
import bpy, numpy as np, json
from pathlib import Path
text=bpy.context.space_data.text if bpy.context.space_data and bpy.context.space_data.type=='TEXT_EDITOR' else None
folder=(Path(bpy.path.abspath(text.filepath)) if text and text.filepath else Path(__file__)).resolve().parent
src=folder/'setup_R13_04P.py'; old=set(bpy.data.objects)
exec(compile(src.read_bytes(),str(src),'exec'),{'__name__':'setup_p_for_r','__file__':str(src)})
col=bpy.data.collections['R13_04J_BRAZOS_MONTADOS_INDEPENDIENTES']; parts=[o for o in col.objects if o not in old and o.type=='MESH']; assert len(parts)==8
report=json.loads((folder/'R13_04R_Informe.json').read_text())
for row in report:
    role,side=row['role'],row['side']
    prefix=role+'_R13_04'+('P' if role=='Hombrera' else 'J')+'_'+side
    obj=next(o for o in parts if o.name.startswith(prefix))
    with np.load(folder/f'R13_04R_{role}_{side}.npz',allow_pickle=False) as a:v=a['vertices'];f=a['faces']
    inv=np.asarray(obj.matrix_basis.inverted(),dtype=float)
    local=(np.c_[v,np.ones(len(v))]@inv.T)[:,:3]
    me=bpy.data.meshes.new(f'{role}_R13_04R_{side}_mesh');me.from_pydata(local.tolist(),[],f.tolist());me.update()
    for mat in obj.data.materials:me.materials.append(mat)
    for poly in me.polygons:poly.use_smooth=True
    obj.data=me;obj.name=f'{role}_R13_04R_{side}';obj['assembly_revision']='R13.04R';obj['status']='Revision geometrica, NO imprimir aun'
for fn in ('R13_04R_Informe.json','00_ABRIR_R13_04R.md'):
    bpy.data.texts.new(fn).write((folder/fn).read_text(encoding='utf-8'))
bpy.context.view_layer.update(); print('R13.04R: cuatro piezas reparadas; postura P y cuatro piezas M conservadas.')
