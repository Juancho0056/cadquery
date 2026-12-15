"""Ejecutar en Blender despues de mover las piezas. Exporta poses respecto al padre."""
import bpy, json
from pathlib import Path
if not bpy.data.filepath:
    raise RuntimeError('Guarda el .blend primero')
rows=[]
for o in bpy.context.scene.objects:
    if o.get('R13_04E_editable'):
        rows.append({'name':o.name,'id_original':o.get('id_original'),'matrix_basis':[list(r) for r in o.matrix_basis],'matrix_world':[list(r) for r in o.matrix_world],'parent':o.parent.name if o.parent else None})
if len(rows)!=10: raise RuntimeError('Se esperaban 10 objetos editables; encontrados '+str(len(rows)))
p=Path(bpy.data.filepath).parent/'R13_04E_Poses_Usuario.json'
p.write_text(json.dumps(rows,indent=2),encoding='utf-8')
print('Poses guardadas en',p)
