"""Load R13.08B master, add independently movable shoulder guides; no geometry changes."""
import bpy, math, json
from pathlib import Path
from mathutils import Vector, Matrix
text=bpy.context.space_data.text if bpy.context.space_data and bpy.context.space_data.type=='TEXT_EDITOR' else None
folder=(Path(bpy.path.abspath(text.filepath)) if text and text.filepath else Path(__file__)).resolve().parent
old=set(bpy.data.objects)
src=folder/'setup_R13_08B.py'
exec(compile(src.read_bytes(),str(src),'exec'),{'__name__':'setup_r1308b_for_l','__file__':str(src)})
col=bpy.data.collections.get('R13_04J_BRAZOS_MONTADOS_INDEPENDIENTES')
if not col: raise RuntimeError('No se encontró colección de brazos J')
parts=[o for o in col.objects if o not in old and o.type=='MESH']
if len(parts)!=8: raise RuntimeError(f'Esperados 8 componentes, encontrados {len(parts)}')
parent=parts[0].parent
main=next(c for c in bpy.data.collections if col.name in c.children.keys())
guides=bpy.data.collections.new('R13_04L_GUIAS_DE_POSE_NO_IMPRIMIR');main.children.link(guides);guides.hide_render=True

def add_wire(obj,name,c,n,color):
    # c/n are in assembly coordinates; convert to local coordinates of the part.
    m=obj.matrix_basis.copy(); local=m.inverted()@Vector(c); axis=(m.to_3x3().inverted()@Vector(n)).normalized()
    u=axis.cross(Vector((0,1,0))).normalized();v=axis.cross(u).normalized()
    verts=[];edges=[]
    for radius in (3.,4.7):
        start=len(verts)
        verts.extend([tuple(local+radius*(math.cos(i*math.tau/64)*u+math.sin(i*math.tau/64)*v)) for i in range(64)])
        edges.extend([(start+i,start+(i+1)%64) for i in range(64)])
    start=len(verts);verts.extend([tuple(local),tuple(local+5*axis)]);edges.append((start,start+1))
    me=bpy.data.meshes.new(name);me.from_pydata(verts,edges,[]);me.update()
    g=bpy.data.objects.new(name,me);guides.objects.link(g);g.parent=obj;g.matrix_parent_inverse=Matrix.Identity(4);g.matrix_basis=Matrix.Identity(4);g.show_in_front=True;g.hide_render=True;g.hide_select=True;g.display_type='WIRE';g.color=color
    obj['R13_04L_boca_local']=list(local);obj['R13_04L_normal_local']=list(axis)

for side,sign in [('L',-1),('R',1)]:
    for role,z,n,color in [('Hombrera',60.7,(0,0,-1),(1,.3,.2,1)),('Union',60.5,(0,0,1),(.1,.85,.3,1))]:
        obj=next(o for o in parts if o.name.startswith(role+'_R13_04J_'+side))
        c=Vector((sign*37,-3.5,z))
        # Set shoulder pivot at magnet mouth, preserving the assembled mesh exactly.
        if role=='Hombrera':
            m=obj.matrix_basis.copy();p=m.inverted()@c
            obj.data.transform(Matrix.Translation(-p));obj.matrix_basis=m@Matrix.Translation(p);obj.data.update()
        obj['R13_04L_side_original']=side;obj['R13_04L_role']=role;obj['R13_04L_pose_initial']=[list(row) for row in obj.matrix_basis]
        add_wire(obj,f'04L_{role}_{side}_eje_y_borde',c,n,color)
        obj['status']='Pose J de referencia: ajustar hombrera, NO imprimir como definitiva'
for o in bpy.context.selected_objects:o.select_set(False)
shoulder=next(o for o in parts if o.get('R13_04L_role')=='Hombrera' and o.get('R13_04L_side_original')=='R')
shoulder.select_set(True);bpy.context.view_layer.objects.active=shoulder
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            area.spaces.active.region_3d.view_location=Vector((0,0,48));area.spaces.active.region_3d.view_distance=220
bpy.context.view_layer.update()
print('R13.04L: orientar ambas hombreras. Guías siguen cada pieza. Ejecutar exportar_poses_R13_04L.py después de ajustar. No imprimir.')
