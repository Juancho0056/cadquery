"""R12C19G: non-destructive exact Boolean rear magnet supports. Blender runtime gate.
Units mm. Original source mesh is never overwritten. Do not manufacture this revision.
"""
import bpy, bmesh, math, json
from mathutils import Vector
from mathutils.bvhtree import BVHTree


def build_tool(name, rings, seat, collection, parent, n=128):
    c=Vector(seat['center']); axis=Vector(seat['normal']).normalized()
    u=Vector((1,0,0));u=(u-axis*u.dot(axis)).normalized();v=axis.cross(u)
    verts=[tuple(c+z*axis+r*(math.cos(2*math.pi*i/n)*u+math.sin(2*math.pi*i/n)*v)) for z,r in rings for i in range(n)]
    faces=[tuple(range(n-1,-1,-1))]
    for j in range(len(rings)-1):
        for i in range(n):
            a=j*n+i;b=j*n+(i+1)%n
            faces.append((a,b,b+n,a+n))
    faces.append(tuple((len(rings)-1)*n+i for i in range(n)))
    mesh=bpy.data.meshes.new(name+'_mesh');mesh.from_pydata(verts,[],faces);mesh.update()
    ob=bpy.data.objects.new(name,mesh);collection.objects.link(ob);ob.parent=parent
    ob.display_type='WIRE';ob.hide_render=True;ob['status']='Herramienta booleana; no imprimir ni exportar';ob.hide_set(True)
    return ob


def validate_and_build(back,parent,main,report):
    bpy.context.view_layer.update()
    helper=bpy.data.collections.new('R12C19G_HERRAMIENTAS_EDITABLES_NO_EXPORTAR');main.children.link(helper)
    helper.hide_render=True
    back['R12C19G_state']='PENDING'
    mat=back.matrix_world.inverted()@parent.matrix_world
    # A nominal assembly position maps directly from the report into original mesh coordinates.
    def bvh_from(mesh):
        return BVHTree.FromPolygons([v.co.copy() for v in mesh.vertices],[tuple(p.vertices) for p in mesh.polygons],all_triangles=False)
    def volume_topology(mesh):
        bm=bmesh.new();bm.from_mesh(mesh)
        bad=sum(not e.is_manifold or not e.is_contiguous for e in bm.edges)
        degenerate=sum(f.calc_area()<1e-12 for f in bm.faces)
        vol=bm.calc_volume(signed=True)
        # Require one connected vertex/edge graph.
        remaining=set(bm.verts); components=0
        while remaining:
            components+=1;stack=[remaining.pop()]
            while stack:
                for e in stack.pop().link_edges:
                    for v in e.verts:
                        if v in remaining:remaining.remove(v);stack.append(v)
        bm.free();return {'nonmanifold_or_inconsistent_edges':bad,'zero_area_faces':degenerate,'signed_volume_mm3':vol,'components':components}
    old_tree=bvh_from(back.data);old_vol=volume_topology(back.data)['signed_volume_mm3']
    mods=[];tools=[];result={'status':'FAILED','reason':'not evaluated','seats':[],'original_volume_mm3':old_vol}
    try:
        for seat in report['seats']:
            name=seat['name'];z=seat['mouth_mm'];f=seat['floor_mm'];base=seat['base_mm'];r=seat['diameter_outer_mm']/2;b=seat['diameter_bore_mm']/2;ch=seat['chamfer_mm']
            boss=build_tool('UNION_'+name,[(z,r),(base,r)],seat,helper,parent)
            cut=build_tool('CORTE_'+name,[(z-.4,b+ch),(z,b+ch),(z+ch,b),(f,b)],seat,helper,parent)
            tools += [boss,cut]
            for obj,op in [(boss,'UNION'),(cut,'DIFFERENCE')]:
                mod=back.modifiers.new('R12C19G_'+obj.name,'BOOLEAN');mod.operation=op;mod.solver='EXACT';mod.object=obj
                if hasattr(mod,'use_self'):mod.use_self=True
                if hasattr(mod,'use_hole_tolerant'):mod.use_hole_tolerant=True
                mods.append(mod)
        bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get();evaluated=back.evaluated_get(dg);mesh=evaluated.to_mesh()
        try:
            topology=volume_topology(mesh);result.update(topology)
            if topology['nonmanifold_or_inconsistent_edges'] or topology['zero_area_faces'] or topology['components']!=1 or not (old_vol*.94<topology['signed_volume_mm3']<old_vol*1.12):
                raise RuntimeError('Topologia o volumen del resultado fuera de limites: '+str(topology))
            new_tree=bvh_from(mesh)
            for s in report['seats']:
                c=Vector(s['center']);n=Vector(s['normal']).normalized();u=Vector((1,0,0));u=(u-n*u.dot(n)).normalized();v=n.cross(u)
                d=(mat.to_3x3()@n).normalized();floor_errors=[];outer_errors=[];f=s['floor_mm'];z=s['mouth_mm']
                points=[(0.,0.)]+[(r*math.cos(2*math.pi*j/24),r*math.sin(2*math.pi*j/24)) for r in (.75,1.5,2.25,2.95) for j in range(24)]
                for x,y in points:
                    start=mat@(c+u*x+v*y+n*(z-.12))
                    loc,_,_,dist=new_tree.ray_cast(start,d,15.)
                    if loc is None:raise RuntimeError('Sin fondo '+s['name'])
                    floor_errors.append(abs(dist-(f-z+.12)))
                # Outer skin on the footprint must match the original, excluding all supports.
                for x,y in [(0.,0.)]+[(r*math.cos(2*math.pi*j/24),r*math.sin(2*math.pi*j/24)) for r in (1.5,3.,4.6) for j in range(24)]:
                    start=mat@(c+u*x+v*y+n*20.)
                    a=old_tree.ray_cast(start,-d,20.)[3];b=new_tree.ray_cast(start,-d,20.)[3]
                    if a is None or b is None:raise RuntimeError('Rayo exterior perdido '+s['name'])
                    outer_errors.append(abs(a-b))
                check={'name':s['name'],'floor_rays':len(floor_errors),'floor_max_error_mm':max(floor_errors),'outer_rays':len(outer_errors),'outer_max_error_mm':max(outer_errors)};result['seats'].append(check)
                if max(floor_errors)>.025 or max(outer_errors)>.025:raise RuntimeError('Fondo o piel exterior no coincide: '+str(check))
        finally:evaluated.to_mesh_clear()
        result['status']='PASS_PRELIMINARY';result['reason']='Topologia, volumen y rayos locales aprobados en Blender; no certifica impresion.'
        back['status']='R12C19G soportes booleanos editables; NO imprimir';back['R12C19G_state']='PASS_PRELIMINARY'
    except Exception as exc:
        for m in mods:back.modifiers.remove(m)
        result['reason']=str(exc);back['status']='R12C19G pose corregida; fusion fallida; sin nuevos asientos';back['R12C19G_state']='FAILED_ROLLBACK'
        print('R12C19G: FUSION NO APROBADA. Geometria original restaurada. '+str(exc))
    back['R12C19G_result']=json.dumps(result);txt=bpy.data.texts.new('R12C19G_Validacion_Blender.json');txt.write(json.dumps(result,indent=2));bpy.context.view_layer.update()
    return result
