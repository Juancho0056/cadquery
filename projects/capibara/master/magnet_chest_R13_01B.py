"""Editable experimental rebuilt chest seats; transactional runtime guard. Units mm."""
import bpy,bmesh,math,json
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree

def tree(mesh):
    return BVHTree.FromPolygons([v.co.copy() for v in mesh.vertices],[tuple(p.vertices) for p in mesh.polygons],all_triangles=False)

def topology(mesh):
    bm=bmesh.new();bm.from_mesh(mesh)
    bad=sum(not e.is_manifold or not e.is_contiguous for e in bm.edges)
    deg=sum(f.calc_area()<1e-12 for f in bm.faces)
    remaining=set(bm.verts);count=0
    while remaining:
        count+=1;stack=[remaining.pop()]
        while stack:
            for e in stack.pop().link_edges:
                for v in e.verts:
                    if v in remaining:remaining.remove(v);stack.append(v)
    vol=bm.calc_volume(signed=True);bm.free()
    return dict(bad_edges=bad,degenerate=deg,components=count,volume_mm3=vol)

def build(objects,armroot,main,report):
    bpy.context.view_layer.update()
    col=bpy.data.collections.new('R13_01B_HERRAMIENTAS_PECHERA_NO_EXPORTAR');main.children.link(col);col.hide_render=True
    tools=[];mods=[];results=[];status='FAILED_ROLLBACK'
    def create(ob,name,rings,c,n,u,v,xf):
        count=128
        verts=[tuple(xf@(c+z*n+r*(math.cos(i*math.tau/count)*u+math.sin(i*math.tau/count)*v))) for z,r in rings for i in range(count)]
        faces=[tuple(range(count-1,-1,-1))]
        for j in range(len(rings)-1):
            for i in range(count):
                a=j*count+i;b=j*count+(i+1)%count;faces.append((a,b,b+count,a+count))
        faces.append(tuple((len(rings)-1)*count+i for i in range(count)))
        m=bpy.data.meshes.new(name+'_mesh');m.from_pydata(verts,[],faces);m.update()
        tool=bpy.data.objects.new(name,m);col.objects.link(tool);tool.parent=ob;tool.matrix_parent_inverse=Matrix.Identity(4);tool.matrix_basis=Matrix.Identity(4);tool.display_type='WIRE';tool.hide_render=True;tool.hide_set(True);tool['status']='NO EXPORTAR: herramienta booleana';tools.append(tool);return tool
    try:
        for seat in report['chest_proposed_seats']:
            if not seat['pass_screen']:raise RuntimeError('Filtro geometrico no aprobado')
            ob=next(o for o in objects if o['id_original']==seat['part']);name=seat['name'];c=Vector(seat['center']);n=Vector(seat['normal']).normalized();u=Vector((1,0,0));u=(u-n*u.dot(n)).normalized();v=n.cross(u)
            xf=ob.matrix_world.inverted()@armroot.matrix_world;direction=(xf.to_3x3()@n).normalized()
            dg=bpy.context.evaluated_depsgraph_get();ev=ob.evaluated_get(dg);m=ev.to_mesh()
            try:old=tree(m);prior=topology(m)
            finally:ev.to_mesh_clear()
            if prior['bad_edges'] or prior['degenerate'] or prior['components']!=1 or prior['volume_mm3']<=0:raise RuntimeError('Malla previa no apta '+name+' '+str(prior))
            z=seat['mouth_mm'];f=seat['floor_mm'];base=seat['base_mm'];r=seat['diameter_outer_mm']/2;b=seat['diameter_bore_mm']/2;ch=seat['chamfer_mm']
            boss=create(ob,'R13_01B_UNION_'+name,[(z,r),(base,r)],c,n,u,v,xf)
            cut=create(ob,'R13_01B_CORTE_'+name,[(-1,b+ch),(z,b+ch),(z+ch,b),(f,b)],c,n,u,v,xf)
            for tool,op in [(boss,'UNION'),(cut,'DIFFERENCE')]:
                mod=ob.modifiers.new(tool.name,'BOOLEAN');mod.operation=op;mod.solver='EXACT';mod.object=tool;mods.append((ob,mod))
                if hasattr(mod,'use_self'):mod.use_self=True
                if hasattr(mod,'use_hole_tolerant'):mod.use_hole_tolerant=True
            bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get();ev=ob.evaluated_get(dg);m=ev.to_mesh()
            try:
                after=topology(m);new=tree(m)
                if after['bad_edges'] or after['degenerate'] or after['components']!=1 or not .8*prior['volume_mm3']<after['volume_mm3']<1.2*prior['volume_mm3']:raise RuntimeError('Topologia/volumen '+name+' '+str(after))
                errors=[];outer=[];thickness=[]
                for radius in (0.,.75,1.5,2.25,2.95):
                    for j in range(24 if radius else 1):
                        offset=radius*(math.cos(j*math.tau/24)*u+math.sin(j*math.tau/24)*v)
                        # Start before the original armor: verify clear insertion all the way to floor.
                        start=xf@(c+offset-1.2*n);loc,_,_,dist=new.ray_cast(start,direction,25.)
                        if loc is None:raise RuntimeError('Fondo ausente '+name)
                        errors.append(abs(dist-(f+1.2)))
                        next_start=xf@(c+offset+(f+.04)*n)
                        exit_hit,_,_,exit_dist=new.ray_cast(next_start,direction,25.)
                        if exit_hit is None:raise RuntimeError('Salida exterior ausente '+name)
                        thickness.append(exit_dist+.04)
                for radius in (0.,1.5,3.,4.6):
                    for j in range(24 if radius else 1):
                        offset=radius*(math.cos(j*math.tau/24)*u+math.sin(j*math.tau/24)*v);start=xf@(c+offset+30*n)
                        a=old.ray_cast(start,-direction,40.)[3];bb=new.ray_cast(start,-direction,40.)[3]
                        if a is None or bb is None:raise RuntimeError('Piel exterior ausente '+name)
                        outer.append(abs(a-bb))
                if max(errors)>.035 or max(outer)>.035 or min(thickness)<1.2:raise RuntimeError('Fondo o exterior fuera de tolerancia '+name)
                results.append(dict(name=name,prior=prior,after=after,floor_max_error_mm=max(errors),outer_max_error_mm=max(outer),minimum_sampled_axial_floor_mm=min(thickness)))
            finally:ev.to_mesh_clear()
        status='PASS_PRELIMINARY';reason='Ambos alojamientos de pechera aprobados en Blender: topologia, fondo, reserva axial y piel local; fuerza y fabricacion pendientes.'
    except Exception as exc:
        for ob,mod in reversed(mods):ob.modifiers.remove(mod)
        reason=str(exc)
        for tool in tools:tool['status']='NO EXPORTAR: candidato retirado por fallo de validacion'
    for seat in report['chest_proposed_seats']:
        ob=next(o for o in objects if o['id_original']==seat['part']);ob['R13_01B_seat_status']=status
    result=dict(status=status,reason=reason,seats=results)
    bpy.data.texts.new('R13_01B_Validacion_Blender.json').write(json.dumps(result,indent=2));bpy.context.view_layer.update();print('R13_01B '+status+' '+reason);return result
