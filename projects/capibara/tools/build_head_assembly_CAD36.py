#!/usr/bin/env python3
"""CAD36: removable mask with integrated side discs, lateral magnetic coupling.
Builds on CAD34, not the rejected CAD35. No original files are overwritten.
The lateral bosses intentionally add material outside the original shell.
Requires manifold3d for --build; no print approval without a physical trial.
"""
import argparse
import hashlib
import json
from pathlib import Path
import tempfile
import shutil
import zipfile
import xml.etree.ElementTree as ET

import numpy as np
import trimesh

from cad07_body_reference import body
from cad34_assembly import load, pair
from cad32_magnet_audit import locator, hits
from build_head_assembly_CAD35 import checked, geometry_check
from build_head_CAD32 import mask_colors

R = 3.1
DEPTH = 2.95
FLOOR = 1.2
BOSS_R = 4.35
GAP = .4
DISC_THICKNESS = 4.35
RIB_R = 2.0
MAX_OUTWARD_CHANGE = 9.0
MAX_RIB_LENGTH = 24.0


def mesh(data):
    return checked(trimesh.Trimesh(*data, process=False))


def data(m):
    return m.vertices, m.faces


def axis_cylinder(side, y, z, a, b, radius):
    if b <= a:
        raise ValueError('Invalid axial length')
    t = trimesh.transformations.rotation_matrix(side*np.pi/2, [0, 1, 0])
    t[:3, 3] = [side*(a+b)/2, y, z]
    return trimesh.creation.cylinder(radius=radius, height=b-a,
                                     sections=96, transform=t)


def outer(loc, side, y, z):
    q = sorted(side*x for x in hits(loc, [-80,y,z], [80,y,z], 0))
    if len(q)%2 or not q or q[-1]<=0:
        return None
    return q[-2], q[-1]


def footprint(loc, side, y, z, radius):
    samples = []
    for r in (0.,radius/2,radius):
        for a in np.linspace(0,2*np.pi,32 if r else 1,endpoint=False):
            q = outer(loc,side,y+r*np.cos(a),z+r*np.sin(a))
            if q is not None:
                samples.append(q)
    return samples


def layout(helmet, disc, side):
    loc = locator(data(helmet))
    v = disc.vertices
    y,z = (v[:,1:].min(0)+v[:,1:].max(0))/2
    center = outer(loc,side,y,z)
    support = footprint(loc,side,y,z,BOSS_R)
    if center is None or len(support)<33:
        raise ValueError('No adequate shell support under side disc')
    surface_max = max(b for a,b in support)
    # Seat is entirely outside sampled original shell. Root overlaps it;
    # no original wall is drilled. Root intrusion is screened against body.
    root = center[1]-.65
    face = surface_max+DEPTH+FLOOR+.15
    inner = face+GAP
    old_outer = float((side*v[:,0]).max())
    extension = inner+DISC_THICKNESS-old_outer
    if extension>MAX_OUTWARD_CHANGE:
        raise ValueError('Disc would extend too far: '+str(extension))
    return dict(side=side,y=float(y),z=float(z),root=float(root),
                helmet_face=float(face),disc_inner=float(inner),
                disc_outer=float(inner+DISC_THICKNESS),
                outward_change_mm=float(extension),
                support_rays=len(support))


def union(items):
    return checked(trimesh.boolean.union(items,engine='manifold'))


def cut(a,b):
    return checked(trimesh.boolean.difference([a,b],engine='manifold'))


def intersection_volume(a,b):
    if np.any(a.bounds[1]<b.bounds[0]) or np.any(b.bounds[1]<a.bounds[0]):
        return 0.
    m = trimesh.boolean.intersection([a,b],engine='manifold')
    return abs(float(m.volume)) if m is not None and len(m.faces) else 0.


def build_helmet(original, layouts):
    bosses=[]; pockets=[]
    for p in layouts:
        s,y,z=p['side'],p['y'],p['z']
        a,b=p['root'],p['helmet_face']
        boss=axis_cylinder(s,y,z,a,b,BOSS_R)
        pocket=axis_cylinder(s,y,z,b-DEPTH,b+.15,R)
        if intersection_volume(original,boss)<2.:
            raise ValueError('Weak shell attachment')
        if intersection_volume(original,pocket)>.001:
            raise ValueError('Pocket would cut original helmet')
        bosses.append(boss);pockets.append(pocket)
    result=union([original,*bosses])
    for p in pockets:
        result=cut(result,p)
    return result


def disc_pocket(p):
    return axis_cylinder(p['side'],p['y'],p['z'],
                         p['disc_inner']-.15,p['disc_inner']+DEPTH,R)


def solid_disc(original,p):
    s=p['side']
    v=original.vertices.copy()
    a,b=(s*v[:,0]).min(),(s*v[:,0]).max()
    # Preserve original radial silhouette; stretch axial profile only.
    v[:,0]=s*(p['disc_inner']+(s*v[:,0]-a)*DISC_THICKNESS/(b-a))
    return checked(trimesh.Trimesh(v,original.faces,process=False))


def build_disc(original,p):
    return cut(solid_disc(original,p),disc_pocket(p))


def sphere(p,r):
    m=trimesh.creation.icosphere(subdivisions=2,radius=r)
    m.apply_translation(p)
    return m


def rib(a,b):
    # Rounded, full solid section; no thin strip or point contact.
    return checked(trimesh.util.concatenate([sphere(a,RIB_R),
                                             sphere(b,RIB_R)]).convex_hull)


def anchor_options(mask,p):
    s,y,z=p['side'],p['y'],p['z']
    v=mask.vertices
    # Sample the whole lateral edge, not only the nearest 18 vertices.
    # Prefer contact on the visible mask edge, away from its eyes.
    keep=(s*v[:,0]>=18.)&(v[:,1]<y-2.)&(abs(v[:,2]-z)<13.)
    v=v[keep]
    if not len(v):
        return []
    target=np.array([s*(p['disc_outer']-1.4),y-4.4,z])
    dist=np.linalg.norm(v-target,axis=1)
    selected={}
    for i in np.argsort(dist):
        if dist[i]>MAX_RIB_LENGTH+8.:
            break
        q=v[i]; key=tuple(np.floor(q/1.5).astype(int))
        if key not in selected:
            selected[key]=q
    return list(selected.values())[:220]


def distance_function(m):
    import vtk
    from build_arm_union_CAD07 import polydata
    fn=vtk.vtkImplicitPolyDataDistance()
    fn.SetInput(polydata(m.vertices,m.faces))
    return fn.EvaluateFunction


def segment_clear(a,b,distance):
    # The connector is contained in the radius-RIB_R capsule. Sample its
    # centerline at <=0.4 mm, adding a conservative half-step margin.
    count=max(1,int(np.ceil(np.linalg.norm(b-a)/.4)))
    return all(distance(q.tolist())>=RIB_R+.20
               for q in np.linspace(a,b,count+1))


def route_options(a,b,p):
    side=p['side']
    # An exterior rail is parallel to Y. Reach it at the anchor's own Y,
    # instead of crossing the shell on a diagonal toward the disc.
    # Bound the rail envelope to the allowed maximum disc extension.
    limit=p['disc_outer']-p['outward_change_mm']+MAX_OUTWARD_CHANGE-RIB_R
    minimum=max(abs(a[0]),abs(b[0]),p['helmet_face']+RIB_R+.4)
    for x in (minimum,min(minimum+1.4,limit),limit):
        if x>limit+1e-8:continue
        x=side*x
        for forward in (0.,2.,4.):
            exit_point=a+np.array([0.,-forward,0.])
            for lift in (0.,2.,-2.):
                p1=np.array([x,exit_point[1],exit_point[2]+lift])
                p2=np.array([x,b[1],b[2]])
                points=[a,exit_point,p1,p2,b]
                points=[points[0]]+[q for i,q in enumerate(points[1:],1)
                                   if np.linalg.norm(q-points[i-1])>1e-7]
                yield points


def make_attachment(mask, disc, p, obstacles, helmet):
    from collections import Counter
    errors=Counter()
    distance=distance_function(helmet)
    candidates=anchor_options(mask,p)
    side,y,z=p['side'],p['y'],p['z']
    # Use the disc's front rim, away from its magnet pocket.
    targets=[np.array([side*(p['disc_outer']-1.4),y-d,z+dz])
             for d,dz in [(4.4,0.),(4.8,0.),(4.2,2.),(4.2,-2.)]]
    for b in targets:
        if distance(b.tolist())<RIB_R+.20:
            errors['disc_endpoint_too_close_to_helmet']+=1;continue
        for anchor in candidates:
            # Move the center of the rounded root outwards while retaining
            # a minimum solid intersection with the original mask.
            for shift in (0.,.6,1.2,1.5):
                a=anchor+np.array([side*shift,0.,0.])
                if distance(a.tolist())<RIB_R+.20:
                    errors['mask_root_too_close_to_helmet']+=1;continue
                root=sphere(a,RIB_R)
                if intersection_volume(mask,root)<2.:
                    errors['insufficient_mask_root']+=1;continue
                for points in route_options(a,b,p):
                    if not all(segment_clear(q,w,distance)
                               for q,w in zip(points,points[1:])):
                        errors['exterior_route_intersects_helmet']+=1;continue
                    length=sum(np.linalg.norm(w-q) for q,w in zip(points,points[1:]))
                    if length>MAX_RIB_LENGTH+12.:
                        errors['route_too_long']+=1;continue
                    r=union([rib(q,w) for q,w in zip(points,points[1:])])
                    # Reserve the magnet pocket before attaching the rib.
                    # A rounded connector can otherwise refill an already cut seat.
                    pocket=disc_pocket(p)
                    intrusion=intersection_volume(r,pocket)
                    if intrusion>1e-6:
                        try:
                            r=cut(r,pocket)
                        except ValueError:
                            errors['pocket_trim_disconnected_rib']+=1;continue
                    if intersection_volume(mask,r)<2. or intersection_volume(disc,r)<2.:
                        errors['insufficient_rib_attachment_after_trim']+=1;continue
                    if pair(data(r),data(helmet))['overlap_points']:
                        errors['sampled_helmet_collision']+=1;continue
                    blocked=[name for name,d in obstacles.items()
                             if pair(data(r),d)['overlap_points']]
                    if blocked:
                        errors['rib_blocked_by_'+','.join(blocked)]+=1;continue
                    # Reject a route that traps the rib during initial withdrawal.
                    # Full assembled removal is checked again before export.
                    v,f=data(r)
                    if all(pair((v+[0,-dy,0],f),data(helmet))['overlap_points']==0
                           for dy in (.5,1.,2.,3.,4.,6.,8.)):
                        removal='straight'
                    elif all(pair((v+[0,-dy,dz],f),data(helmet))['overlap_points']==0
                             for dy,dz in [(.5,.5),(1,1),(2,2),(3,2),(4,2),(6,1),(8,0)]):
                        removal='lift_then_forward'
                    else:
                        errors['rib_removal_blocked']+=1;continue
                    return r,dict(anchor_mm=anchor.tolist(),root_center_mm=a.tolist(),
                                  disc_end_mm=b.tolist(),route_mm=[q.tolist() for q in points],
                                  route_length_mm=float(length),rib_diameter_mm=2*RIB_R,
                                  removal_precheck=removal,pocket_intrusion_removed_mm3=float(intrusion),rejected=dict(errors))
    raise ValueError('No exterior lateral rib: '+json.dumps(
        dict(side=side,anchor_count=len(candidates),rejections=dict(errors))))


def verify_pocket(m,p,role):
    loc=locator(data(m))
    s,y,z=p['side'],p['y'],p['z']
    for r in (0.,1.5,2.8):
        for t in np.linspace(0,2*np.pi,24 if r else 1,endpoint=False):
            yy,zz=y+r*np.cos(t),z+r*np.sin(t)
            q=sorted(s*x for x in hits(loc,[-80,yy,zz],[80,yy,zz],0))
            if len(q)%2:
                raise ValueError('Invalid pocket intersections')
            intervals=list(zip(q[::2],q[1::2]))
            if role=='helmet':
                target=p['helmet_face']-DEPTH
                ok=any(abs(b-target)<.05 and b-a>=FLOOR-.05 for a,b in intervals)
                empty=not any(a<p['helmet_face']-.05 and b>target+.05
                              for a,b in intervals)
            else:
                target=p['disc_inner']+DEPTH
                ok=any(abs(a-target)<.05 and b-a>=FLOOR-.05 for a,b in intervals)
                empty=not any(a<target-.05 and b>p['disc_inner']+.05
                              for a,b in intervals)
            if not (ok and empty):
                raise ValueError('Pocket floor or depth failed '+json.dumps(
                    dict(role=role,side=s,y=float(yy),z=float(zz),
                         radius=float(r),floor_ok=bool(ok),cavity_empty=bool(empty),
                         target=float(target),intervals=intervals)))


def topology(m):
    counts=np.bincount(m.edges_unique_inverse,minlength=len(m.edges_unique))
    return dict(boundary_edges=int(np.count_nonzero(counts==1)),
                nonmanifold_edges=int(np.count_nonzero(counts>2)),
                exact_duplicate_vertices=int(len(m.vertices)-len(np.unique(m.vertices,axis=0))),watertight=bool(m.is_watertight),
                winding_consistent=bool(m.is_winding_consistent),
                volume_mm3=float(m.volume),
                degenerate_faces=int(np.count_nonzero(m.area_faces<=1e-10)),
                components=len(m.split(only_watertight=False)),
                triangles=len(m.faces))


def checked_stage(m,stage,report):
    stats=topology(m)
    report.setdefault('topology_checks',{})[stage]=stats
    try:
        return checked(m)
    except ValueError as e:
        raise ValueError(stage+': '+json.dumps(stats)) from e


def assemble_mask(mask, discs, layouts, routes, report):
    # Use uncut disks and uncut connectors for this union. Joining separately
    # cut surfaces on the same cylindrical boundary is numerically fragile.
    # Each connector was already verified in its trimmed form by the search.
    raw_ribs=[]
    for route in routes:
        points=np.asarray(route['route_mm'])
        raw_ribs.append(union([rib(a,b) for a,b in zip(points,points[1:])]))
    for p in layouts:
        if intersection_volume(mask,disc_pocket(p))>.001:
            raise ValueError('Disc pocket would cut original mask')
    full=checked_stage(trimesh.boolean.union([mask,*discs,*raw_ribs],
                                            engine='manifold'),
                       'mask_solid_union',report)
    cutters=[disc_pocket(p) for p in layouts]
    # Perform one difference with both disjoint cylinders. No recutting an
    # already coincident bore surface or deleting triangles to force approval.
    result=checked_stage(trimesh.boolean.difference([full,*cutters],
                                                    engine='manifold'),
                         'mask_final_difference',report)
    report['final_pocket_checks']=[]
    for p,pocket in zip(layouts,cutters):
        residual=intersection_volume(result,pocket)
        if residual>.001:
            raise ValueError('Residual material in final magnet cavity: '+str(residual))
        verify_pocket(result,p,'disc')
        report['final_pocket_checks'].append(dict(side=p['side'],
            residual_mm3=float(residual),depth_verified=True,floor_verified=True))
    return result


CORE_NS='http://schemas.microsoft.com/3dmanufacturing/core/2015/02'
MODEL_PATH='3D/3dmodel.model'


def write_indexed_3mf(path,m,name):
    # Preserve vertex identities and original triangle indices, unlike STL.
    ET.register_namespace('',CORE_NS)
    def tag(n):return '{'+CORE_NS+'}'+n
    root=ET.Element(tag('model'),unit='millimeter')
    resources=ET.SubElement(root,tag('resources'))
    obj=ET.SubElement(resources,tag('object'),id='1',type='model',name=name)
    geo=ET.SubElement(obj,tag('mesh'))
    verts=ET.SubElement(geo,tag('vertices'))
    faces=ET.SubElement(geo,tag('triangles'))
    for x,y,z in m.vertices:
        ET.SubElement(verts,tag('vertex'),x=format(float(x),'.17g'),
                      y=format(float(y),'.17g'),z=format(float(z),'.17g'))
    for a,b,c in m.faces:
        ET.SubElement(faces,tag('triangle'),v1=str(int(a)),v2=str(int(b)),v3=str(int(c)))
    build=ET.SubElement(root,tag('build'))
    ET.SubElement(build,tag('item'),objectid='1')
    types=b'<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>'
    rels=b'<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>'
    with zipfile.ZipFile(path,'w',compression=zipfile.ZIP_DEFLATED) as z:
        z.writestr('[Content_Types].xml',types)
        z.writestr('_rels/.rels',rels)
        z.writestr(MODEL_PATH,ET.tostring(root,encoding='utf-8',xml_declaration=True))


def read_indexed_3mf(path):
    ns={'m':CORE_NS}
    with zipfile.ZipFile(path) as z:
        if z.testzip() is not None:
            raise ValueError('Corrupt 3MF package')
        root=ET.fromstring(z.read(MODEL_PATH))
    if root.get('unit')!='millimeter':
        raise ValueError('Unexpected 3MF units')
    verts=root.findall('./m:resources/m:object/m:mesh/m:vertices/m:vertex',ns)
    faces=root.findall('./m:resources/m:object/m:mesh/m:triangles/m:triangle',ns)
    v=np.array([[float(q.get(k)) for k in ('x','y','z')] for q in verts])
    f=np.array([[int(q.get(k)) for k in ('v1','v2','v3')] for q in faces],dtype=np.int64)
    return trimesh.Trimesh(v,f,process=False)


def export_formats(folder,k,m,layouts,report):
    role='disc' if k.startswith('Mascara') else 'helmet'
    path=folder/(k+'.3mf')
    write_indexed_3mf(path,m,k)
    restored=checked_stage(read_indexed_3mf(path),k+'_3mf_roundtrip',report)
    if not np.array_equal(restored.vertices,m.vertices) or not np.array_equal(restored.faces,m.faces):
        raise ValueError('3MF changed indexed mesh '+k)
    for p in layouts:
        verify_pocket(restored,p,role)
    info=dict(indexed_3mf=path.name,stl_status='pending')
    stl=folder/(k+'.stl')
    try:
        m.export(stl)
        restored=trimesh.load(stl,force='mesh')
        checked_stage(restored,k+'_stl_roundtrip',report)
        for p in layouts:
            verify_pocket(restored,p,role)
        info.update(stl_status='passed',stl=stl.name)
    except (ValueError,RuntimeError) as e:
        # Do not release an invalid STL or block inspection of the valid NPZ.
        # Diagnose the STL's loss of connectivity with an exact coordinate weld.
        info.update(stl_status='rejected',stl_reason=str(e))
        if stl.exists():
            try:
                raw=trimesh.load(stl,force='mesh',process=False)
                v,inverse=np.unique(raw.vertices,axis=0,return_inverse=True)
                exact=trimesh.Trimesh(v,inverse[raw.faces],process=False)
                report.setdefault('topology_checks',{})[k+'_stl_exact_weld']=topology(exact)
            except (ValueError,RuntimeError) as diagnostic:
                info['stl_exact_weld_error']=str(diagnostic)
            stl.unlink()
    return info


def main(project,out,build):
    prior=json.loads((project/'generated'/'CAD34'/'manifest.json').read_text(encoding='utf-8'))
    if prior['revision']!='CAD34':
        raise ValueError('Wrong baseline')
    parts=load(project,prior); names=prior['head_assets']
    head={k:mesh(parts[n]) for k,n in names.items()}
    refs=body(project/'master')
    obstacles={**refs,**{n:d for n,d in parts.items()
                         if n not in (*names.values(),prior['cover_asset'])}}
    audit=project/'generated'/'CAD36_side_audit.json'
    report=dict(revision='CAD36',baseline='CAD34',physical_approval=False,
                seat_diameter_mm=2*R,seat_depth_mm=DEPTH,min_floor_mm=FLOOR,
                status='layout only',layouts=[])
    def save():
        audit.write_text(json.dumps(report,indent=2),encoding='utf-8')
        print(json.dumps(report,indent=2),flush=True)
    try:
        for k,s in [('discL',-1),('discR',1)]:
            report['layouts'].append(layout(head['helmet'],head[k],s))
        save()
        if not build:
            return
        if out.exists():
            raise FileExistsError(out)
        import manifold3d  # noqa: F401
        layouts=report['layouts']
        report['stage']='helmet_and_individual_seats'
        helmet=build_helmet(head['helmet'],layouts)
        raw_discs=[solid_disc(head[k],p) for k,p in zip(('discL','discR'),layouts)]
        discs=[cut(d,disc_pocket(p)) for d,p in zip(raw_discs,layouts)]
        for p,d in zip(layouts,discs):
            verify_pocket(helmet,p,'helmet')
            verify_pocket(d,p,'disc')
        report['stage']='connector_search'
        ribs=[]; report['ribs']=[]
        for p,d in zip(layouts,discs):
            r,info=make_attachment(head['mask'],d,p,obstacles,helmet)
            ribs.append(r);report['ribs'].append(info)
            print('Exterior rib accepted: '+json.dumps(info),flush=True)
        report['stage']='final_mask_union_and_pockets'
        mask=assemble_mask(head['mask'],raw_discs,layouts,report['ribs'],report)
        report['stage']='assembled_collision_and_removal'
        report['removal']=geometry_check({'helmet':helmet,'mask':mask},obstacles)
        report['stage']='export_and_roundtrip'
        report['status']='sampled geometry candidate; visual and physical trials pending'
        out.parent.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
            folder=Path(tmp);assets={};report['formats']={}
            for k,m in [('Casco_CAD36',helmet),('Mascara_con_discos_CAD36',mask)]:
                payload=dict(vertices=m.vertices,faces=m.faces)
                if k.startswith('Mascara'):
                    labels=mask_colors(m.vertices,m.faces)
                    if set(np.unique(labels))!={0,1}:
                        raise ValueError('Eye material missing')
                    payload['materials']=labels
                path=folder/(k+'.npz');np.savez_compressed(path,**payload)
                report['formats'][k]=export_formats(folder,k,m,layouts,report)
                assets[k]=dict(sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                               triangles=len(m.faces),volume_mm3=float(m.volume))
            report['stage']='completed'
            report['stl_complete']=all(f['stl_status']=='passed' for f in report['formats'].values())
            report['status']=('sampled geometry candidate; visual and physical trials pending'
                              if report['stl_complete'] else
                              'indexed visual candidate; STL validation incomplete; not approved for printing')
            report['assets']=assets
            (folder/'head_candidate.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
            out.mkdir(exist_ok=False)
            for f in folder.iterdir():
                shutil.move(str(f),str(out/f.name))
        save()
    except (ValueError,RuntimeError,ImportError) as e:
        report.update(status='rejected; CAD34 unchanged',reason=str(e))
        save()
        raise SystemExit(2)


if __name__=='__main__':
    project=Path(__file__).resolve().parent.parent
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--build',action='store_true')
    p.add_argument('--output',type=Path,default=project/'generated'/'CAD36')
    a=p.parse_args()
    main(project,a.output,a.build)
