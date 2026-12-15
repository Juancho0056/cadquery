"""R13.04N: load master M, replace only both shoulder meshes in candidate pose."""
import bpy, numpy as np, json, math
from pathlib import Path
from mathutils import Vector, Matrix
text=bpy.context.space_data.text if bpy.context.space_data and bpy.context.space_data.type=='TEXT_EDITOR' else None
folder=(Path(bpy.path.abspath(text.filepath)) if text and text.filepath else Path(__file__)).resolve().parent
src=folder/'setup_R13_04M.py'; old=set(bpy.data.objects)
exec(compile(src.read_bytes(),str(src),'exec'),{'__name__':'setup_r1304m_for_n','__file__':str(src)})
col=bpy.data.collections['R13_04J_BRAZOS_MONTADOS_INDEPENDIENTES']; parts=[o for o in col.objects if o not in old and o.type=='MESH'];assert len(parts)==8
report=json.loads((folder/'R13_04N_Informe.json').read_text())
oldguides=bpy.data.collections.get('R13_04L_GUIAS_DE_POSE_NO_IMPRIMIR')
if oldguides:oldguides.hide_viewport=True;oldguides.hide_render=True
main=next(c for c in bpy.data.collections if col.name in c.children.keys());guides=bpy.data.collections.new('R13_04N_GUIAS_MAGNETICAS_NO_IMPRIMIR');main.children.link(guides);guides.hide_render=True
for row in report:
 s=row['side'];o=next(o for o in parts if o.name.startswith('Hombrera_R13_04J_'+s));u=next(o for o in parts if o.name.startswith('Union_R13_04J_'+s))
 with np.load(folder/f'R13_04N_Hombrera_{s}.npz',allow_pickle=False) as a:v=a['vertices'];f=a['faces']
 c=np.array(row['new_mouth']);me=bpy.data.meshes.new('Hombrera_R13_04N_'+s+'_mesh');me.from_pydata((v-c).tolist(),[],f.tolist());me.update()
 for mat in o.data.materials:me.materials.append(mat)
 for poly in me.polygons:poly.use_smooth=True
 o.data=me;o.matrix_parent_inverse=Matrix.Identity(4);o.matrix_basis=Matrix.Translation(Vector(c));o.name='Hombrera_R13_04N_'+s;o['assembly_revision']='R13.04N';o['status']='Pose candidata inferida (intercambio + giro 180°); verificar visual y físicamente';o['old_mouth_assembly']=row['old_mouth'];o['new_mouth_assembly']=row['new_mouth'];o['magnet_mm']='6 x 2.7';o['mouth_diameter_mm']=6.2;o['depth_mm']=2.95
 for tag,center,color in [('NUEVA_HOMBRERA',c,(.2,.8,.35,1)),('UNION_DORADA',(c[0],c[1],60.5),(.25,.65,.95,1)),('ANTERIOR_CERRADO',row['old_mouth'],(.95,.4,.2,1))]:
  verts=[(center[0]+3.1*math.cos(i*math.tau/64),center[1]+3.1*math.sin(i*math.tau/64),center[2]) for i in range(64)];e=[(i,(i+1)%64) for i in range(64)];gm=bpy.data.meshes.new(tag+'_'+s);gm.from_pydata(verts,e,[]);gm.update();g=bpy.data.objects.new(tag+'_'+s,gm);guides.objects.link(g);g.parent=o.parent;g.matrix_parent_inverse=Matrix.Identity(4);g.matrix_basis=Matrix.Identity(4);g.display_type='WIRE';g.show_in_front=True;g.hide_select=True;g.hide_render=True;g.color=color
bpy.data.texts.new('R13_04N_Informe.json').write((folder/'R13_04N_Informe.json').read_text());guides.hide_viewport=True
bpy.context.view_layer.update();print('N: dos hombreras sustituidas, seis piezas M intactas, candidato de pose; comprobar antes de imprimir.')
