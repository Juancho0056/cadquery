"""Export actual pose and magnet axis relationships in assembly coordinates."""
import bpy,json,math
from pathlib import Path
from mathutils import Vector
text=bpy.context.space_data.text if bpy.context.space_data and bpy.context.space_data.type=='TEXT_EDITOR' else None
folder=(Path(bpy.path.abspath(text.filepath)) if text and text.filepath else Path(__file__)).resolve().parent
col=bpy.data.collections.get('R13_04J_BRAZOS_MONTADOS_INDEPENDIENTES')
if not col:raise RuntimeError('Cargar setup_R13_04L.py primero')
bpy.context.view_layer.update()
rows=[]
for o in col.objects:
    if 'R13_04L_role' not in o:continue
    M=o.parent.matrix_world.inverted()@o.matrix_world
    c=M@Vector(o['R13_04L_boca_local']);n=(M.to_3x3()@Vector(o['R13_04L_normal_local'])).normalized()
    rows.append(dict(name=o.name,role=o['R13_04L_role'],source_side=o['R13_04L_side_original'],matrix=[list(row) for row in M],center=list(c),normal=list(n),initial_matrix=[list(row) for row in o['R13_04L_pose_initial']]))
if len(rows)!=4:raise RuntimeError('No están las cuatro piezas con guías R13.04L')
pairs=[]
for a in [r for r in rows if r['role']=='Hombrera']:
    c=Vector(a['center']);n=Vector(a['normal'])
    b=min([r for r in rows if r['role']=='Union'],key=lambda r:(Vector(r['center'])-c).length)
    d=c-Vector(b['center']);u=Vector(b['normal']);ax=d.dot(u);lat=(d-ax*u).length;angle=math.degrees(math.acos(max(-1,min(1,-n.dot(u)))))
    pairs.append(dict(shoulder=a['name'],union=b['name'],mouth_axial_mm=ax,lateral_offset_mm=lat,opposition_error_deg=angle))
path=folder/'R13_04L_Poses_Usuario.json';path.write_text(json.dumps({'units':'mm','parts':rows,'pairs':pairs},indent=2),encoding='utf-8');print('Guardado:',path)
