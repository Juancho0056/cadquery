import bpy,json
from pathlib import Path
if not bpy.data.filepath: raise RuntimeError('Guarde el .blend primero')
rows=[{'name':o.name,'id_original':o.get('id_original'),'matrix_basis':[list(r) for r in o.matrix_basis],'matrix_world':[list(r) for r in o.matrix_world]} for o in bpy.context.scene.objects if o.get('R13_04F_editable')]
assert len(rows)==8,len(rows)
p=Path(bpy.data.filepath).parent/'R13_04F_Poses_Usuario.json';p.write_text(json.dumps(rows,indent=2));print(p)
