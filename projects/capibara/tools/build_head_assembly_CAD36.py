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


def build_disc(original,p):
    s,y,z=p['side'],p['y'],p['z']
    v=original.vertices.copy()
    a,b=(s*v[:,0]).min(),(s*v[:,0]).max()
    # Preserve original radial silhouette; stretch axial profile only.
    v[:,0]=s*(p['disc_inner']+(s*v[:,0]-a)*DISC_THICKNESS/(b-a))
    d=checked(trimesh.Trimesh(v,original.faces,process=False))
    pocket=axis_cylinder(s,y,z,p['disc_inner']-.15,p['disc_inner']+DEPTH,R)
    return cut(d,pocket)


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
    target=np.array([s*(p['disc_outer']-1.4),y-4.4,z])
    # Only lateral mask wall; leave eyes and central face untouched.
    keep=(s*v[:,0]>=18.)&(v[:,1]<y-2.)&(abs(v[:,2]-z)<11.)
    v=v[keep]
    if not len(v):
        return []
    dist=np.linalg.norm(v-target,axis=1)
    result=[]
    for i in np.argsort(dist):
        a=v[i]
        if dist[i]>MAX_RIB_LENGTH:
            break
        if all(np.linalg.norm(a-q)>1.4 for q in result):
            result.append(a)
        if len(result)==18:
            break
    return [(a,target) for a in result]


def make_attachment(mask, disc, p, obstacles, helmet):
    errors=[]
    for a,b in anchor_options(mask,p):
        for outward in (0.,1.5,3.):
            # Route a rounded rib toward the existing disc forward edge.
            mid=(a+b)/2
            mid[0]=p['side']*(max(abs(a[0]),abs(b[0]))+outward)
            r=union([rib(a,mid),rib(mid,b)])
            if intersection_volume(mask,r)<2. or intersection_volume(disc,r)<2.:
                errors.append('insufficient rib attachment');continue
            if pair(data(r),data(helmet))['overlap_points']:
                errors.append('rib intersects helmet');continue
            blocked=[name for name,d in obstacles.items()
                     if pair(data(r),d)['overlap_points']]
            if blocked:
                errors.append('rib blocked by '+','.join(blocked));continue
            return r,dict(anchor_mm=a.tolist(),disc_end_mm=b.tolist(),
                          route_mid_mm=mid.tolist(),rib_diameter_mm=2*RIB_R)
    raise ValueError('No lateral rib: '+str(p['side'])+' '+str(errors[:12]))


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
                raise ValueError('Pocket floor or depth failed '+role+' '+str(s))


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
        helmet=build_helmet(head['helmet'],layouts)
        discs=[build_disc(head[k],p) for k,p in zip(('discL','discR'),layouts)]
        for p,d in zip(layouts,discs):
            verify_pocket(helmet,p,'helmet')
            verify_pocket(d,p,'disc')
        ribs=[]; report['ribs']=[]
        for p,d in zip(layouts,discs):
            r,info=make_attachment(head['mask'],d,p,obstacles,helmet)
            ribs.append(r);report['ribs'].append(info)
        mask=union([head['mask'],*discs,*ribs])
        for p in layouts:
            verify_pocket(mask,p,'disc')
        report['removal']=geometry_check({'helmet':helmet,'mask':mask},obstacles)
        report['status']='sampled geometry candidate; visual and physical trials pending'
        out.parent.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
            folder=Path(tmp);assets={}
            for k,m in [('Casco_CAD36',helmet),('Mascara_con_discos_CAD36',mask)]:
                payload=dict(vertices=m.vertices,faces=m.faces)
                if k.startswith('Mascara'):
                    labels=mask_colors(m.vertices,m.faces)
                    if set(np.unique(labels))!={0,1}:
                        raise ValueError('Eye material missing')
                    payload['materials']=labels
                path=folder/(k+'.npz');np.savez_compressed(path,**payload)
                m.export(folder/(k+'.stl'))
                checked(trimesh.load(folder/(k+'.stl'),force='mesh'))
                assets[k]=dict(sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                               triangles=len(m.faces),volume_mm3=float(m.volume))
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
