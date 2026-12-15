"""R13.04P: load complete M master; replace shoulder shells with aligned candidates."""
import bpy,numpy as np,json,math
from pathlib import Path
from mathutils import Vector,Matrix
text=bpy.context.space_data.text if bpy.context.space_data and bpy.context.space_data.type=='TEXT_EDITOR' else None
folder=(Path(bpy.path.abspath(text.filepath)) if text and text.filepath else Path(__file__)).resolve().parent
src=folder/'setup_R13_04M.py';old=set(bpy.data.objects)
exec(compile(src.read_bytes(),str(src),'exec'),{'__name__':'setup_r1304m_for_p','__file__':str(src)})
col=bpy.data.collections['R13_04J_BRAZOS_MONTADOS_INDEPENDIENTES'];parts=[o for o in col.objects if o not in old and o.type=='MESH'];assert len(parts)==8
report=json.loads((folder/'R13_04P_Informe.json').read_text())
for row in report:
 s=row['side'];o=next(o for o in parts if o.name.startswith('Hombrera_R13_04J_'+s));c=np.array(row['internal_mouth'])
 with np.load(folder/f'R13_04P_Hombrera_{s}.npz',allow_pickle=False) as a:v=a['vertices'];f=a['faces']
 me=bpy.data.meshes.new('Hombrera_R13_04P_'+s+'_mesh');me.from_pydata((v-c).tolist(),[],f.tolist());me.update()
 for mat in o.data.materials:me.materials.append(mat)
 for poly in me.polygons:poly.use_smooth=True
 o.data=me;o.matrix_parent_inverse=Matrix.Identity(4);o.matrix_basis=Matrix.Translation(Vector(c));o.name='Hombrera_R13_04P_'+s;o['assembly_revision']='R13.04P';o['status']='Candidata: pose inclinada y cavidades reconstruidas; revisar visualmente';o['magnet_mm']='6 x 2.7';o['mouth_diameter_mm']=6.2;o['depth_mm']=2.95;o['internal_mouth_assembly']=row['internal_mouth'];o['accessory_mouth_assembly']=row['accessory_mouth'];o['accessory_normal']=row['accessory_normal']
# Legacy L guides do not correspond to the new pose. Keep hidden.
legacy=bpy.data.collections.get('R13_04L_GUIAS_DE_POSE_NO_IMPRIMIR')
if legacy:legacy.hide_viewport=True;legacy.hide_render=True
main=next(c for c in bpy.data.collections if col.name in c.children.keys());guides=bpy.data.collections.new('R13_04P_GUIAS_MAGNETICAS_NO_IMPRIMIR');main.children.link(guides);guides.hide_render=True
for row in report:
 s=row['side'];o=next(x for x in parts if x.name.startswith('Hombrera_R13_04P_'+s));u=next(x for x in parts if x.name.startswith('Union_R13_04J_'+s))
 for tag,obj,center,axis,color in [('HOMBRERA',o,row['internal_mouth'],[0,0,-1],(.8,.2,.1,1)),('BRAZO',u,[row['internal_mouth'][0],-3.5,60.5],[0,0,1],(.1,.8,.3,1)),('ACCESORIO',o,row['accessory_mouth'],row['accessory_normal'],(.2,.6,.95,1))]:
  mat=obj.matrix_basis.copy();c=mat.inverted()@Vector(center);n=(mat.to_3x3().inverted()@Vector(axis)).normalized();a=n.cross(Vector((0,1,0))).normalized();b=n.cross(a).normalized();v=[tuple(c+3.1*(math.cos(i*math.tau/64)*a+math.sin(i*math.tau/64)*b)) for i in range(64)];e=[(i,(i+1)%64) for i in range(64)];v.extend([tuple(c),tuple(c+4*n)]);e.append((64,65));me=bpy.data.meshes.new(tag+'_'+s);me.from_pydata(v,e,[]);me.update();g=bpy.data.objects.new('04P_'+tag+'_'+s,me);guides.objects.link(g);g.parent=obj;g.matrix_parent_inverse=Matrix.Identity(4);g.matrix_basis=Matrix.Identity(4);g.show_in_front=True;g.hide_render=True;g.hide_select=True;g.display_type='WIRE';g.color=color
for fn in ('R13_04P_Informe.json','00_ABRIR_R13_04P.md'):
 bpy.data.texts.new(fn).write((folder/fn).read_text(encoding='utf-8'))
guides.hide_viewport=True;bpy.context.view_layer.update();print('R13.04P: hombreras con pose corregida y nuevos alojamientos. Otras seis piezas M conservadas. Revisar antes de imprimir.')
