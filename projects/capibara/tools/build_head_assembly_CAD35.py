#!/usr/bin/env python3
"""CAD35 candidate: bilateral hidden mask-to-helmet magnetic seats.
Default is a non-destructive audit. --build requires manifold3d and produces
new STL/NPZ only after all sampled geometry checks pass. Assembly mm.
"""
import argparse
import hashlib
import json
import shutil
import tempfile
from pathlib import Path
from collections import Counter

import numpy as np
import trimesh

from cad07_body_reference import body
from cad34_assembly import load, pair
from cad32_magnet_audit import locator, hits
from build_head_CAD32 import mask_colors

SEAT_R = 3.1
DEPTH = 2.95
FLOOR = 1.2
BOSS_R = 4.35
GAP = 0.4
BOND = 0.3
MAX_EXTENSION = 4.0


def offsets(radius):
    yield 0., 0.
    for r in (radius / 2, radius):
        for t in np.linspace(0, 2*np.pi, 24, endpoint=False):
            yield r*np.cos(t), r*np.sin(t)


def intervals(loc, x, z):
    h = sorted(hits(loc, [x, -100, z], [x, 100, z], 1))
    if len(h) % 2:
        return []
    return [(a, b) for a, b in zip(h[::2], h[1::2]) if b-a > 1e-5]


def planes(mask, helmet, mask_pocket, helmet_pocket, rejected=None):
    def reject(reason):
        if rejected is not None:
            rejected[reason]+=1
        return None
    # A flat base must intersect the original wall over the sampled footprint.
    # A flat seat must leave a full floor behind it, not just on the center ray.
    m0 = max(a for a, b in mask) + BOND
    h1 = min(b for a, b in helmet) - BOND
    if m0 > min(b for a, b in mask)-BOND:
        return reject('mask_footprint_curvature')
    if h1 < max(a for a, b in helmet)+BOND:
        return reject('helmet_footprint_curvature')
    m1 = max(max(b for a,b in mask)+.1,
             max(a for a,b in mask_pocket)+DEPTH+FLOOR)
    h0 = min(min(a for a,b in helmet)-.1,
             min(b for a,b in helmet_pocket)-DEPTH-FLOOR)
    ext_m = m1-min(b for a,b in mask)
    ext_h = max(a for a,b in helmet)-h0
    if h0-m1 < GAP:
        return reject('insufficient_space_for_floors')
    if max(ext_m, ext_h) > MAX_EXTENSION:
        return reject('boss_extension_limit')
    # Minimum viable boss lengths need not be the final mating planes.
    # Extend only within the existing 4 mm limit, to bridge modest gaps.
    extra=max(0., h0-m1-.8)
    add_m=min(extra/2,MAX_EXTENSION-ext_m)
    add_h=min(extra-add_m,MAX_EXTENSION-ext_h)
    add_m+=min(extra-add_m-add_h,MAX_EXTENSION-ext_m-add_m)
    m1+=add_m
    h0-=add_h
    ext_m+=add_m
    ext_h+=add_h
    if h0-m1 > 1.2:
        return reject('gap_exceeds_reachable_extension')
    return dict(mask_base=m0, mask_face=m1, helmet_face=h0, helmet_base=h1,
                face_gap=h0-m1, max_extension=max(ext_m,ext_h),
                score=ext_m+ext_h+2*(h0-m1))


def site(ml, hl, x, z, rejected=None):
    def scan(r):
        ma, he = [], []
        for dx,dz in offsets(r):
            m = intervals(ml,x+dx,z+dz)
            h = intervals(hl,x+dx,z+dz)
            if not m:
                if rejected is not None: rejected['mask_missing_footprint']+=1
                return None
            a,b = m[0]
            following = [(c,d) for c,d in h if c >= b-.015]
            if not following:
                if rejected is not None: rejected['helmet_missing_behind_mask']+=1
                return None
            c,d = following[0]
            ma.append((a,b)); he.append((c,d))
        return ma,he
    full = scan(BOSS_R)
    pocket = scan(SEAT_R)
    if full is None or pocket is None:
        return None
    p = planes(*full,*pocket,rejected=rejected)
    return None if p is None else dict(x=float(x),z=float(z),**p)


def frame(side, yaw=0., pitch=0.):
    # Right-handed local coordinates; local +Y is the shared magnet axis.
    # Mirrored yaw and common pitch preserve bilateral symmetry.
    pivot=np.array([22.*side,-26.,84.])
    rz=trimesh.transformations.rotation_matrix(np.deg2rad(side*yaw),[0,0,1])
    rx=trimesh.transformations.rotation_matrix(np.deg2rad(pitch),[1,0,0])
    t=rz@rx
    t[:3,3]=pivot-t[:3,:3]@pivot
    return t


def local_data(data,t):
    return ((data[0]-t[:3,3])@t[:3,:3],data[1])


def candidates(ml,hl):
    # Original API retained for existing regression tests.
    result=[]
    for x in np.arange(19.,26.01,1.):
        for z in np.arange(75.,94.01,1.):
            left=site(ml,hl,-x,z)
            if left is None: continue
            right=site(ml,hl,x,z)
            if right is not None:
                result.append(dict(left=left,right=right,score=left['score']+right['score']))
    return sorted(result,key=lambda row:row['score'])


def oriented_candidates(data):
    result=[]; diagnostic=[]
    angles=[(0,0),(25,0),(-25,0),(45,0),(-45,0),(60,0),(-60,0),
            (0,20),(0,-20),(35,20),(-35,20),(35,-20),(-35,-20)]
    for yaw,pitch in angles:
        rejected=Counter(); sides={}
        for side in (-1,1):
            t=frame(side,yaw,pitch)
            ml,hl=(locator(local_data(data[k],t)) for k in ('mask','helmet'))
            sides[side]={}
            for x in np.arange(14.,28.01,1.):
                for z in np.arange(73.,99.01,1.):
                    p=site(ml,hl,side*x,z,rejected)
                    if p is not None:
                        p.update(frame=t.tolist(),yaw_deg=float(side*yaw),pitch_deg=float(pitch))
                        sides[side][(float(x),float(z))]=p
        matched=sorted(sides[-1].keys() & sides[1].keys())
        for key in matched:
            left,right=(sides[side][key] for side in (-1,1))
            result.append(dict(left=left,right=right,score=left['score']+right['score']+.01*(abs(yaw)+abs(pitch))))
        entry=dict(yaw_deg=yaw,pitch_deg=pitch,left=len(sides[-1]),right=len(sides[1]),
                   bilateral=len(matched),rejections=dict(rejected))
        diagnostic.append(entry)
        print(json.dumps(entry),flush=True)
    return sorted(result,key=lambda row:row['score']),diagnostic


def cylinder(x,z,a,b,r):
    # Trimesh cylinders are Z-aligned; rotate the local axis to Y.
    if b <= a:
        raise ValueError('Nonpositive cylinder length')
    t=trimesh.transformations.rotation_matrix(-np.pi/2,[1,0,0])
    t[:3,3]=[x,(a+b)/2,z]
    return trimesh.creation.cylinder(radius=r,height=b-a,sections=96,transform=t)


def checked(m):
    if not (m.is_watertight and m.is_winding_consistent and m.volume>0
            and np.all(m.area_faces>1e-10) and len(m.split(only_watertight=False))==1):
        raise ValueError('Invalid or disconnected mesh')
    return m


def mesh(data):
    return checked(trimesh.Trimesh(*data,process=False))


def modify(original,sites,role):
    bosses=[]; cuts=[]
    for p in sites:
        x,z=p['x'],p['z']
        if role=='mask':
            a,b=p['mask_base'],p['mask_face']
            cut=(b-DEPTH,b+.1)
        else:
            a,b=p['helmet_face'],p['helmet_base']
            cut=(a-.1,a+DEPTH)
        t=np.asarray(p.get('frame',np.eye(4)))
        boss=cylinder(x,z,a,b,BOSS_R); boss.apply_transform(t)
        pocket=cylinder(x,z,*cut,SEAT_R); pocket.apply_transform(t)
        bosses.append(boss)
        cuts.append(pocket)
    fused=checked(trimesh.boolean.union([original,*bosses],engine='manifold'))
    return checked(trimesh.boolean.difference([fused,*cuts],engine='manifold'))


def verify_seats(original, modified, sites, role):
    for p in sites:
        t=np.asarray(p.get('frame',np.eye(4)))
        old=locator(local_data((original.vertices,original.faces),t))
        new=locator(local_data((modified.vertices,modified.faces),t))
        face=p[role+'_face']
        for dx,dz in offsets(SEAT_R-.12):
            x,z=p['x']+dx,p['z']+dz
            o=intervals(old,x,z); n=intervals(new,x,z)
            if role=='mask':
                a,b=o[0]
                target=face-DEPTH
                ok=any(abs(c-a)<.025 and abs(d-target)<.025 and
                       d-c>=FLOOR-.025 for c,d in n)
            else:
                a,b=next((a,b) for a,b in o if a>=face-.015)
                target=face+DEPTH
                ok=any(abs(d-b)<.025 and abs(c-target)<.025 and
                       d-c>=FLOOR-.025 for c,d in n)
            if not ok:
                raise ValueError('Seat floor / outer surface ray failed '+role)
        # Confirm the annular rim remains present at the mouth plane.
        for dx,dz in offsets((BOSS_R+SEAT_R)/2):
            if dx*dx+dz*dz <= SEAT_R**2:
                continue
            n=intervals(new,p['x']+dx,p['z']+dz)
            if not any(abs((b if role=='mask' else a)-face)<.025 for a,b in n):
                raise ValueError('Seat rim ray failed '+role)


def geometry_check(modified,obstacles):
    data={k:(m.vertices,m.faces) for k,m in modified.items()}
    for k,d in data.items():
        for name,other in obstacles.items():
            if pair(d,other)['overlap_points']:
                raise ValueError('Static overlap '+k+'/'+name)
    if pair(data['mask'],data['helmet'])['overlap_points']:
        raise ValueError('Mask/helmet overlap')
    # CAD31/32 considered an initial lift. Retain that alternative rather
    # than rejecting all otherwise valid candidates on a straight-only path.
    v,f=data['mask']
    paths={
        'straight': [(0,0),(.5,0),(1,0),(2,0),(3,0),(4,0),(6,0),(8,0),(12,0),(16,0),(30,0)],
        'lift_then_forward': [(0,0),(.5,.5),(1,1),(2,2),(3,2),(4,2),(6,1),(8,0),(12,0),(16,0),(30,0)],
    }
    blockers={}
    for label,points in paths.items():
        clear=True
        samples=0
        for a,b in zip(points,points[1:]):
            count=int(np.ceil(np.linalg.norm(np.subtract(b,a))/.5))
            for dy,dz in np.linspace(a,b,count+1)[1:]:
                moved=(v+[0,-dy,dz],f)
                samples+=1
                for name,other in {**obstacles,'helmet':data['helmet']}.items():
                    if pair(moved,other)['overlap_points']:
                        blockers[label]={'part':name,'dy':float(dy),'dz':float(dz)}
                        clear=False
                        break
                if not clear:
                    break
            if not clear:
                break
        if clear:
            return {'path':label,'checkpoints_mm':points,'samples':samples,
                    'max_step_mm':.5,'continuous_certification':False}
    raise ValueError('Removal blocked: '+json.dumps(blockers))


def main(project,out,build=False):
    prev=json.loads((project/'generated'/'CAD34'/'manifest.json').read_text(encoding='utf-8'))
    if prev['revision']!='CAD34':
        raise ValueError('Wrong baseline')
    parts=load(project,prev); names=prev['head_assets']
    original={k:mesh(parts[names[k]]) for k in ('mask','helmet')}
    refs=body(project/'master')
    obstacles={**refs,**{n:d for n,d in parts.items()
                        if n not in (names['mask'],names['helmet'],prev['cover_asset'])}}
    proposals,diagnostic=oriented_candidates({k:parts[names[k]] for k in ('mask','helmet')})
    report={'revision':'CAD35','status':'audit only; no seats cut',
            'diameter_mm':2*SEAT_R,'depth_mm':DEPTH,'min_floor_mm':FLOOR,
            'boss_diameter_mm':2*BOSS_R,'nominal_min_face_gap_mm':GAP,
            'candidate_count':len(proposals),'candidates':proposals[:24],
            'search_diagnostics':diagnostic,'physical_approval':False}
    audit_path=project/'generated'/'CAD35_search_audit.json'
    audit_path.write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps(report,indent=2))
    if not build:
        return
    if out.exists():
        raise FileExistsError(out)
    if not proposals:
        print('No safe bilateral site found; original geometry unchanged. See '+str(audit_path))
        raise SystemExit(2)
    try:
        import manifold3d  # noqa: F401
    except ImportError as e:
        raise RuntimeError('Install manifold3d in the CAD Python environment to build') from e
    errors=[]
    for p in proposals[:24]:
        sites=[p['left'],p['right']]
        try:
            result={k:modify(m,sites,k) for k,m in original.items()}
            for k,m in result.items():
                verify_seats(original[k],m,sites,k)
            removal=geometry_check(result,obstacles)
        except (ValueError,RuntimeError) as e:
            errors.append({'site':p,'error':str(e)})
            continue
        break
    else:
        raise ValueError('All sampled candidate builds rejected: '+json.dumps(errors))
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        folder=Path(tmp)
        assets={}
        for k,m in result.items():
            name={'mask':'Mascara_CAD35','helmet':'Casco_CAD35'}[k]
            data=dict(vertices=m.vertices,faces=m.faces)
            if k=='mask':
                data['materials']=mask_colors(m.vertices,m.faces)
                if set(np.unique(data['materials']))!={0,1}:
                    raise ValueError('Eye material lost')
            f=folder/(name+'.npz')
            np.savez_compressed(f,**data)
            m.export(folder/(name+'.stl'))
            checked(trimesh.load(folder/(name+'.stl'),force='mesh'))
            assets[k]={'name':name,'sha256':hashlib.sha256(f.read_bytes()).hexdigest(),
                       'triangles':len(m.faces),'volume_mm3':float(m.volume)}
        report.update(status='candidate passed sampled checks; physical trial pending',
                      selected=p,assets=assets,rejected=errors,removal=removal,
                      unchanged_baseline='CAD34',retention_scope='mask-to-helmet only')
        (folder/'head_candidate.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
        out.mkdir(exist_ok=False)
        for f in folder.iterdir():
            shutil.move(str(f),str(out/f.name))
    print(json.dumps(report,indent=2))


if __name__=='__main__':
    project=Path(__file__).resolve().parent.parent
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output',type=Path,default=project/'generated'/'CAD35')
    p.add_argument('--build',action='store_true')
    a=p.parse_args()
    main(project,a.output,a.build)
