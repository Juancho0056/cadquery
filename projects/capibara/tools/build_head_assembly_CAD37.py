#!/usr/bin/env python3
"""CAD37: hidden conformal magnet seats, no exterior rods.
CAD34 remains immutable. Original lateral discs retain their pose.
Run --build for candidates; dimensions are configurable, not physical approval.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import tempfile
import shutil

import numpy as np
import trimesh
from scipy.spatial import Delaunay

from cad07_body_reference import body
from cad34_assembly import load
from cad32_magnet_audit import locator, hits
from build_head_assembly_CAD35 import (frame, local_data, intervals, cylinder,
                                      checked, geometry_check)
from build_head_assembly_CAD36 import (data, intersection_volume,
                                      export_formats, checked_stage)
from build_head_CAD32 import mask_colors

FLOOR=1.2
GAP=.4
MAX_GAP=1.2
MAX_EXT=4.
RIM=1.2


def rays(ml,hl,x,z):
    m=intervals(ml,x,z)
    h=intervals(hl,x,z)
    if not m:
        return None
    a,b=m[0]
    following=[(c,d) for c,d in h if c>=b-.015]
    if not following:
        return None
    c,d=following[0]
    return a,b,c,d


def samples(radius,rings=2,n=16):
    points=[(0.,0.)]
    for r in np.linspace(radius/rings,radius,rings):
        points.extend((r*np.cos(t),r*np.sin(t))
                      for t in np.linspace(0,2*np.pi,n,endpoint=False))
    return np.asarray(points)


def sample_walls(ml,hl,x,z,xy):
    q=[rays(ml,hl,x+dx,z+dz) for dx,dz in xy]
    if any(v is None for v in q):
        return None
    return np.asarray(q)


def choose_planes(walls,pocket,depth):
    a,b,c,d=walls.T
    pa,pb,pc,pd=pocket.T
    if min(np.min(b-a),np.min(d-c))<.6:
        return None,'thin_root'
    mf=max(b.max()+.08,pa.max()+depth+FLOOR+.08)
    hf=min(c.min()-.08,pd.min()-depth-FLOOR-.08)
    if hf-mf<GAP:
        return None,'insufficient_internal_clearance'
    em=mf-b.min()
    eh=c.max()-hf
    if max(em,eh)>MAX_EXT:
        return None,'extension_limit'
    extra=max(0.,hf-mf-.8)
    dm=min(extra/2,MAX_EXT-em)
    dh=min(extra-dm,MAX_EXT-eh)
    dm+=min(extra-dm-dh,MAX_EXT-em-dm)
    mf+=dm
    hf-=dh
    if hf-mf>MAX_GAP:
        return None,'excess_gap'
    return dict(mask_face=float(mf),helmet_face=float(hf),
                face_gap_mm=float(hf-mf),
                score=float(em+eh+dm+dh+2*(hf-mf))),None


def proposal(ml,hl,x,z,r,depth,diag):
    walls=sample_walls(ml,hl,x,z,samples(r+RIM))
    if walls is None:
        diag['no_paired_footprint']+=1
        return None
    pocket=sample_walls(ml,hl,x,z,samples(r))
    if pocket is None:
        diag['no_pocket_footprint']+=1
        return None
    p,why=choose_planes(walls,pocket,depth)
    if p is None:
        diag[why]+=1
        return None
    return dict(x=float(x),z=float(z),**p)


def search(original,r,depth):
    candidates=[]
    diagnostics=[]
    # Include forehead and chin and more central positions, not only temples.
    angles=[(0,0),(25,0),(-25,0),(45,0),(-45,0),
            (0,30),(0,-30),(0,55),(0,-55),(0,80),(0,-80),
            (30,30),(-30,30),(30,-30),(-30,-30)]
    for yaw,pitch in angles:
        side_results={}
        rejected=Counter()
        for side in (-1,1):
            t=frame(side,yaw,pitch)
            transformed={k:local_data(data(v),t) for k,v in original.items()}
            ml,hl=(locator(transformed[k]) for k in ('mask','helmet'))
            v=transformed['mask'][0]
            lo,hi=v.min(0),v.max(0)
            zs=np.arange(np.ceil(lo[2]+r+RIM),hi[2]-r-RIM+.001,1.5)
            xs=np.arange(max(5.,r+RIM+.5),max(abs(lo[0]),abs(hi[0]))-r-RIM+.001,1.5)
            side_results[side]=[]
            for x in xs:
                for z in zs:
                    p=proposal(ml,hl,side*x,z,r,depth,rejected)
                    if p:
                        p.update(frame=t.tolist(),yaw_deg=side*yaw,pitch_deg=pitch)
                        side_results[side].append(p)
        # Real reference is slightly asymmetric. Match nearby sites rather
        # than requiring exact identical scan coordinates.
        right=side_results[1]
        count=0
        for left in side_results[-1]:
            matches=[q for q in right if abs(q['x']+left['x'])<=1.6
                     and abs(q['z']-left['z'])<=1.6]
            for q in sorted(matches,key=lambda q:q['score'])[:2]:
                score=left['score']+q['score']+.03*(abs(yaw)+abs(pitch))
                score+=abs(q['x']+left['x'])+abs(q['z']-left['z'])
                candidates.append(dict(left=left,right=q,score=score))
                count+=1
        info=dict(yaw=yaw,pitch=pitch,left=len(side_results[-1]),
                  right=len(right),bilateral=count,rejected=dict(rejected))
        diagnostics.append(info)
        print(json.dumps(info),flush=True)
    return sorted(candidates,key=lambda q:q['score']),diagnostics


def shaped_boss(ml,hl,p,r,depth,role):
    # Dense disk heightfield follows the actual shell, instead of demanding
    # a shared flat root plane across the curved surface.
    xy=samples(r+RIM,4,96)
    walls=sample_walls(ml,hl,p['x'],p['z'],xy)
    pocket=sample_walls(ml,hl,p['x'],p['z'],samples(r,3,72))
    if walls is None or pocket is None:
        raise ValueError('Dense footprint rejected')
    planes,why=choose_planes(walls,pocket,depth)
    if planes is None:
        raise ValueError('Dense planes rejected: '+why)
    # Shared planes are recalculated once per pair of mating bosses below.
    a,b,c,d=walls.T
    if role=='mask':
        base=b-np.minimum(.6,(b-a)*.5)
        face=p['mask_face']
        low,high=base,np.full(len(base),face)
    else:
        base=c+np.minimum(.6,(d-c)*.5)
        face=p['helmet_face']
        low,high=np.full(len(base),face),base
    if np.min(high-low)<=.1:
        raise ValueError('Nonpositive conformal boss')
    coords=xy+[p['x'],p['z']]
    n=len(xy)
    v=np.vstack([np.column_stack([coords[:,0],low,coords[:,1]]),
                 np.column_stack([coords[:,0],high,coords[:,1]])])
    triangles=Delaunay(xy).simplices.copy()
    # CCW in XZ has normal -Y. Bottom points outward.
    delta=xy[triangles[:,1:]]-xy[triangles[:,0,None]]
    sign=delta[:,0,0]*delta[:,1,1]-delta[:,0,1]*delta[:,1,0]
    triangles[sign<0]=triangles[sign<0][:,[0,2,1]]
    f=[*triangles,*(triangles[:,::-1]+n)]
    outer=np.arange(n-96,n)
    for i,j in zip(outer,np.roll(outer,-1)):
        f.extend([[j,i,i+n],[j,i+n,j+n]])
    m=checked(trimesh.Trimesh(v,np.asarray(f),process=False))
    m.apply_transform(np.asarray(p['frame']))
    return m


def refined_sites(original,pair,r,depth):
    result=[]
    for p in (pair['left'],pair['right']):
        t=np.asarray(p['frame'])
        ml,hl=(locator(local_data(data(original[k]),t)) for k in ('mask','helmet'))
        w=sample_walls(ml,hl,p['x'],p['z'],samples(r+RIM,4,96))
        q=sample_walls(ml,hl,p['x'],p['z'],samples(r,3,72))
        if w is None or q is None:
            raise ValueError('Dense paired footprint missing')
        planes,why=choose_planes(w,q,depth)
        if planes is None:
            raise ValueError('Dense paired planes: '+why)
        result.append(({**p,**planes},ml,hl))
    return result


def hidden(boss,locs):
    # Reject protrusion beyond the original assembled head silhouette in
    # six cardinal directions. Sample vertices and triangle centers.
    points=np.vstack([boss.vertices,boss.triangles_center])
    for q in points:
        for axis in range(3):
            a=q.copy();b=q.copy()
            a[axis]=-120.;b[axis]=160.
            h=[v for loc in locs for v in hits(loc,a,b,axis)]
            if not h or q[axis]<min(h)-.035 or q[axis]>max(h)+.035:
                raise ValueError('Boss outside original head silhouette axis '+str(axis))


def build_parts(original,sites,r,depth,locs,report):
    result={}
    for role in ('mask','helmet'):
        bosses=[];cuts=[]
        for p,ml,hl in sites:
            boss=shaped_boss(ml,hl,p,r,depth,role)
            hidden(boss,locs)
            if intersection_volume(original[role],boss)<2.:
                raise ValueError('Insufficient conformal attachment '+role)
            bosses.append(boss)
            face=p[role+'_face']
            a,b=(face-depth,face+.15) if role=='mask' else (face-.15,face+depth)
            tool=cylinder(p['x'],p['z'],a,b,r)
            tool.apply_transform(np.asarray(p['frame']))
            cuts.append(tool)
        joined=checked_stage(trimesh.boolean.union([original[role],*bosses],engine='manifold'),role+'_union',report)
        result[role]=checked_stage(trimesh.boolean.difference([joined,*cuts],engine='manifold'),role+'_difference',report)
    return result


def verify(m,original,sites,r,depth,role):
    for p,_,_ in sites:
        t=np.asarray(p['frame'])
        old=locator(local_data(data(original),t))
        new=locator(local_data(data(m),t))
        face=p[role+'_face']
        for dx,dz in samples(r-.10,3,48):
            x,z=p['x']+dx,p['z']+dz
            o=intervals(old,x,z)
            n=intervals(new,x,z)
            if role=='mask':
                a,b=o[0]
                target=face-depth
                ok=any(abs(c-a)<.035 and abs(d-target)<.035 and d-c>=FLOOR-.035 for c,d in n)
                empty=not any(c<face-.04 and d>target+.04 for c,d in n)
            else:
                a,b=next((a,b) for a,b in o if a>=face-.035)
                target=face+depth
                ok=any(abs(d-b)<.035 and abs(c-target)<.035 and d-c>=FLOOR-.035 for c,d in n)
                empty=not any(c<target-.04 and d>face+.04 for c,d in n)
            if not(ok and empty):
                raise ValueError('Pocket floor, cavity or outer wall changed '+role)
        for dx,dz in samples(r+RIM*.5,1,48)[1:]:
            n=intervals(new,p['x']+dx,p['z']+dz)
            if not any(abs((d if role=='mask' else c)-face)<.035 for c,d in n):
                raise ValueError('Missing pocket rim '+role)


def main(project,out,build,diameter,depth):
    if not (3.5<=diameter<=6.2 and 1.0<=depth<=2.95):
        raise ValueError('Candidate diameter 3.5..6.2 and depth 1..2.95 mm only')
    prior=json.loads((project/'generated'/'CAD34'/'manifest.json').read_text(encoding='utf-8'))
    if prior['revision']!='CAD34':raise ValueError('Wrong baseline')
    parts=load(project,prior);names=prior['head_assets']
    original={k:checked(trimesh.Trimesh(*parts[names[k]],process=False)) for k in ('mask','helmet')}
    locs=[locator(parts[n]) for n in names.values()]
    obstacles={**body(project/'master'),**{n:d for n,d in parts.items()
                 if n not in (names['mask'],names['helmet'],prior['cover_asset'])}}
    r=diameter/2
    audit=project/'generated'/'CAD37_hidden_audit.json'
    report=dict(revision='CAD37',baseline='CAD34',status='audit',physical_approval=False,
                diameter_mm=diameter,depth_mm=depth,min_floor_mm=FLOOR,
                original_discs_preserved=True,rejections=[])
    def save():
        audit.write_text(json.dumps(report,indent=2),encoding='utf-8')
        print(json.dumps(report,indent=2),flush=True)
    if build and out.exists():raise FileExistsError(out)
    pairs,report['search_diagnostics']=search(original,r,depth)
    report['candidate_count']=len(pairs)
    report['best_candidates']=pairs[:12]
    if not build:
        save();return
    import manifold3d
    for pair in pairs[:48]:
        try:
            sites=refined_sites(original,pair,r,depth)
            result=build_parts(original,sites,r,depth,locs,report)
            for role,m in result.items():verify(m,original[role],sites,r,depth,role)
            removal=geometry_check(result,obstacles)
        except (ValueError,RuntimeError,StopIteration) as e:
            report['rejections'].append(dict(candidate=pair,reason=str(e)))
            print('Rejected: '+str(e),flush=True);continue
        break
    else:
        report['status']='no hidden seat validated; CAD34 unchanged'
        save();raise SystemExit(2)
    report.update(status='indexed candidate; visual and physical tests pending',
                  selected=[p for p,_,_ in sites],removal=removal,formats={})
    # Use indexed 3MF directly, because the CAD36 STL roundtrip lost topology.
    from build_head_assembly_CAD36 import write_indexed_3mf,read_indexed_3mf
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        folder=Path(tmp);assets={}
        for role,m in result.items():
            name='Casco_CAD37' if role=='helmet' else 'Mascara_CAD37'
            payload=dict(vertices=m.vertices,faces=m.faces)
            if role=='mask':
                labels=mask_colors(m.vertices,m.faces)
                if set(np.unique(labels))!={0,1}:raise ValueError('Eye material lost')
                payload['materials']=labels
            p=folder/(name+'.npz');np.savez_compressed(p,**payload)
            f=folder/(name+'.3mf');write_indexed_3mf(f,m,name)
            restored=checked(read_indexed_3mf(f))
            if not np.array_equal(restored.vertices,m.vertices) or not np.array_equal(restored.faces,m.faces):
                raise ValueError('Indexed roundtrip changed mesh')
            verify(restored,original[role],sites,r,depth,role)
            assets[name]=dict(sha256=hashlib.sha256(p.read_bytes()).hexdigest(),
                              triangles=len(m.faces),volume_mm3=float(m.volume))
            report['formats'][name]={'3mf':f.name,'npz':p.name}
        report['assets']=assets
        (folder/'head_candidate.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
        out.mkdir(exist_ok=False)
        for f in folder.iterdir():shutil.move(str(f),str(out/f.name))
    save()


if __name__=='__main__':
    project=Path(__file__).resolve().parent.parent
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--build',action='store_true')
    p.add_argument('--diameter',type=float,default=6.2)
    p.add_argument('--depth',type=float,default=2.95)
    p.add_argument('--output',type=Path,default=project/'generated'/'CAD37')
    a=p.parse_args()
    main(project,a.output,a.build,a.diameter,a.depth)
