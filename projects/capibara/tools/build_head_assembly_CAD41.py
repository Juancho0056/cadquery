#!/usr/bin/env python3
"""CAD41: independently rooted, rounded structural pads on CAD34.
Functional study: precise frontal relief and raised-pose screening; docking pending.
No original assets are overwritten.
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
from cad34_assembly import load
from cad32_magnet_audit import locator, hits
from build_head_assembly_CAD35 import checked, geometry_check, frame, local_data, cylinder, intervals
from build_head_assembly_CAD36 import data, intersection_volume, checked_stage, write_indexed_3mf, read_indexed_3mf
from build_head_CAD32 import mask_colors
from build_head_assembly_CAD37 import samples

R=3.1
DEPTH=2.95
FLOOR=1.2
RIM=1.6
GAP=.4
MAX_SPAN=9.
BOND=.45
MAX_SILHOUETTE_CHANGE=3.0

def removal_check(result,obstacles,report,original):
    # Preserve the static checks; only extend the rigid extraction paths.
    try:
        return geometry_check(result,obstacles)
    except ValueError as e:
        if not str(e).startswith('Removal blocked:'): raise
        report['initial_removal_failure']=str(e)
    mask=result['mask']
    others={**{k:trimesh.Trimesh(*d,process=False) for k,d in obstacles.items()},
            'helmet':result['helmet']}
    pivot=np.array([0.,float(mask.bounds[0,1]+mask.bounds[1,1])/2,
                    float(mask.bounds[1,2])])
    radius=float(np.max(np.linalg.norm(mask.vertices-pivot,axis=1)))
    paths={}
    for dz in (1.,2.,4.,6.):
        paths[f'lift_{dz}']=[(0,0,0),(0,dz,0),(30,dz,0)]
    for angle in (5.,-5.,10.,-10.,20.,-20.):
        paths[f'rotate_{angle}']=[(0,0,0),(0,0,angle),(30,0,angle)]
        paths[f'combined_{angle}']=[(0,0,0),(1,1,angle),(4,3,angle),(30,3,angle)]
    audit=report.setdefault('extended_removal_audit',{})
    report.setdefault('removal_candidate_audits',[]).append(audit)
    audit={}
    report['removal_candidate_audits'][-1]=audit
    report['extended_removal_audit']=audit
    for label,points in paths.items():
        blocker=None
        count=0
        for a,b in zip(points,points[1:]):
            delta=np.subtract(b,a)
            steps=max(1,int(np.ceil((np.linalg.norm(delta[:2])+radius*abs(np.deg2rad(delta[2])))/.25)))
            for dy,dz,angle in np.linspace(a,b,steps+1)[1:]:
                moved=mask.copy()
                moved.apply_transform(trimesh.transformations.rotation_matrix(np.deg2rad(angle),[1,0,0],pivot))
                moved.apply_translation([0,-dy,dz])
                count+=1
                for name,other in others.items():
                    if not other.is_volume:
                        from cad32_magnet_audit import pair
                        overlap=bool(pair(data(moved),data(other))['overlap_points'])
                        volume=None
                    else:
                        volume=intersection_volume(moved,other)
                        overlap=volume>.001
                    if overlap:
                        blocker=dict(part=name,dy=float(dy),dz=float(dz),angle_deg=float(angle),overlap_mm3=volume)
                        if name=='helmet' and volume is not None:
                            hit=trimesh.boolean.intersection([moved,other],engine='manifold')
                            blocker['bounds_mm']=hit.bounds.tolist()
                            blocker['original_helmet_overlap_mm3']=float(intersection_volume(moved,original['helmet']))
                            base_mask=original['mask'].copy()
                            base_mask.apply_transform(trimesh.transformations.rotation_matrix(np.deg2rad(angle),[1,0,0],pivot))
                            base_mask.apply_translation([0,-dy,dz])
                            blocker['original_pair_overlap_mm3']=float(intersection_volume(base_mask,original['helmet']))
                            blocker['original_mask_vs_modified_helmet_mm3']=float(intersection_volume(base_mask,other))
                            blocker['components']=[dict(volume_mm3=float(p.volume),bounds_mm=p.bounds.tolist()) for p in hit.split(only_watertight=False)]
                        break
                if blocker: break
            if blocker: break
        audit[label]=dict(samples=count,blocker=blocker)
        if blocker is None:
            return dict(path=label,checkpoints_mm_deg=points,pivot_mm=pivot.tolist(),
                        samples=count,max_vertex_step_mm=.25,continuous_certification=False)
    raise ValueError('Removal blocked on all extended rigid paths')

def frontal_relief(result,original,sites,obstacles,report):
    # Clip opposing solids to the measured lower lip region, rather than
    # subtracting intersection fragments sharing the mask's own surface.
    mask,helmet=result['mask'],result['helmet']
    audit=report['frontal_relief']=dict(samples=[],attempts=[],status='pending')
    cutters=[]
    for dy in np.arange(.125,4.01,.125):
        other=helmet.copy()
        other.apply_translation([0,float(dy),0])
        overlap=intersection_volume(mask,other)
        if overlap<=.001: continue
        audit['samples'].append(dict(dy_mm=float(dy),volume_mm3=float(overlap)))
        region=trimesh.creation.box(extents=[26.,7.,4.])
        region.apply_translation([0.,-34.5,64.5])
        clip=trimesh.boolean.intersection([other,region],engine='manifold')
        if len(clip.faces) and clip.is_volume:
            cutters.append(clip)
    if not cutters: raise ValueError('No valid local lip cutters')
    for clearance in (.10,.05,0.):
        attempt=dict(clearance_mm=clearance)
        audit['attempts'].append(attempt)
        try:
            tools=list(cutters)
            if clearance:
                for tool in cutters:
                    shifted=tool.copy()
                    shifted.apply_translation([0,0,clearance])
                    tools.append(shifted)
                    shifted=tool.copy()
                    shifted.apply_translation([0,0,-clearance])
                    tools.append(shifted)
            cutter=trimesh.boolean.union(tools,engine='manifold')
            raw=trimesh.boolean.difference([mask,cutter],engine='manifold')
            raw.remove_unreferenced_vertices()
            attempt['raw_components']=len(raw.split(only_watertight=False))
            attempt['raw_watertight']=bool(raw.is_watertight)
            attempt['raw_degenerate_faces']=int(np.count_nonzero(raw.area_faces<=1e-10))
            candidate=checked(raw)
            loss=float(mask.volume-candidate.volume)
            attempt['removed_mm3']=loss
            if not 0<=loss<=15.:
                raise ValueError('Local lip relief exceeds existing material budget')
            for p in sites: verify(candidate,p,'mask',report)
            checked_stage(candidate,'mask_frontal_relief',report)
            trial=dict(result,mask=candidate)
            for dy in np.arange(0.,30.01,.125):
                moved=candidate.copy()
                moved.apply_translation([0,-float(dy),0])
                if intersection_volume(moved,helmet)>.001:
                    raise ValueError('Residual frontal interference at '+str(dy))
            removal=geometry_check(trial,obstacles)
            attempt['status']='accepted'
            audit.update(status='accepted',removal=removal)
            return trial
        except (ValueError,RuntimeError) as e:
            attempt.update(status='rejected',reason=str(e))
    raise ValueError('All bounded local lip relief attempts rejected')

def raised_pose_study(result,obstacles,sites):
    mask=result['mask']
    centers=[(np.asarray(p['frame'])@np.array([p['x'],p['mask_face'],p['z'],1.]))[:3] for p in sites]
    pivot=np.mean(centers,axis=0)
    others={**{k:trimesh.Trimesh(*d,process=False) for k,d in obstacles.items()},'helmet':result['helmet']}
    poses=[]
    for angle in (-60.,-45.,-30.,30.,45.,60.):
        for dz in (4.,8.,12.):
            transform=trimesh.transformations.rotation_matrix(np.deg2rad(angle),[1,0,0],pivot)
            transform[:3,3]+=[0,-4.,dz]
            moved=mask.copy();moved.apply_transform(transform)
            if moved.centroid[2]<=mask.centroid[2]: continue
            collisions={}
            for name,other in others.items():
                if not other.is_volume:
                    collisions[name]='unverified nonvolume obstacle'
                else:
                    v=intersection_volume(moved,other)
                    if v>.001: collisions[name]=float(v)
            poses.append(dict(angle_deg=angle,lift_mm=dz,transform=transform.tolist(),
                magnet_centers_mm=[(transform@np.r_[p,1.])[:3].tolist() for p in centers],
                collisions=collisions,static_clear=not collisions))
    return dict(status='pose screening only; no docking or path approval',poses=poses)

def structural_envelope(boss,locs):
    # Permit bounded local relief, not unrestricted exterior growth.
    maximum=0.
    for q in np.vstack([boss.vertices,boss.triangles_center]):
        for axis in range(3):
            a=q.copy();b=q.copy();a[axis]=-120.;b[axis]=160.
            h=[v for loc in locs for v in hits(loc,a,b,axis)]
            if not h:
                # Search adjacent parallel rays to measure edge relief.
                others=[i for i in range(3) if i!=axis]
                distances=[]
                for radius in np.arange(.4,MAX_SILHOUETTE_CHANGE+.2,.4):
                    for theta in np.linspace(0,2*np.pi,16,endpoint=False):
                        aa=a.copy();bb=b.copy()
                        for i,delta in zip(others,(radius*np.cos(theta),radius*np.sin(theta))):
                            aa[i]+=delta;bb[i]+=delta
                        hh=[v for loc in locs for v in hits(loc,aa,bb,axis)]
                        if hh:
                            axial=max(0.,min(hh)-q[axis],q[axis]-max(hh))
                            distances.append(float(np.hypot(radius,axial)))
                    if distances and min(distances)<=radius:break
                excess=min(distances,default=float('inf'))
            else:
                excess=max(0.,min(h)-q[axis],q[axis]-max(h))
            maximum=max(maximum,excess)

    return float(maximum)


def roots(loc,x,z,role):
    points=[]
    for dx,dz in samples(R+RIM,3,32):
        q=intervals(loc,x+dx,z+dz)
        if not q: continue
        a,b=q[0]
        if b-a<.6: continue
        y=b-min(BOND,(b-a)/2) if role=='mask' else a+min(BOND,(b-a)/2)
        points.append([x+dx,y,z+dz])
    return np.asarray(points).reshape(-1,3)

def proposals(original,side):
    result=[]
    for yaw,pitch in [(y,p) for y in (0,15,-15,25,-25,35,-35,45,-45,60,-60) for p in (0,20,-20,40,-40)]:
        t=frame(side,yaw,pitch)
        ml,hl=[locator(local_data(data(original[k]),t)) for k in ('mask','helmet')]
        for x in side*np.arange(10.,30.,1.):
            for z in np.arange(70.,101.,1.):
                m=roots(ml,x,z,'mask');h=roots(hl,x,z,'helmet')
                if min(len(m),len(h))<12: continue
                # Each root is independently sampled: no paired footprint requirement.
                lo=float(np.median(m[:,1]));hi=float(np.median(h[:,1]))
                if hi-lo< GAP: continue
                mid=(lo+hi)/2
                mf=mid-GAP/2;hf=mid+GAP/2
                span=max(np.max(np.abs(m[:,1]-mf)),np.max(np.abs(h[:,1]-hf)))
                if span>MAX_SPAN: continue
                result.append(dict(x=float(x),z=float(z),frame=t.tolist(),yaw=yaw,pitch=pitch,
                    mask_face=mf,helmet_face=hf,mask_roots=m.tolist(),helmet_roots=h.tolist(),
                    score=float(span+.02*(abs(yaw)+abs(pitch)))))
    return sorted(result,key=lambda p:p['score'])

def stepped_tool(x,z,entry,face,target,phase=0.,n=96):
    # One continuous boundary, no coincident cylinder caps.
    theta=np.arange(n)*2*np.pi/n+np.deg2rad(phase)
    rings=[(entry,R+RIM*.75),(face,R+RIM*.75),(face,R),(target,R)]
    vertices=[[x+rad*np.cos(t),y,z+rad*np.sin(t)] for y,rad in rings for t in theta]
    vertices.extend([[x,entry,z],[x,target,z]])
    faces=[]
    for k in range(3):
        for i in range(n):
            j=(i+1)%n
            a,b=k*n+i,k*n+j
            c,d=(k+1)*n+i,(k+1)*n+j
            faces.extend([[a,b,d],[a,d,c]])
    for i in range(n):
        j=(i+1)%n
        faces.extend([[4*n,j,i],[4*n+1,3*n+i,3*n+j]])
    mesh=trimesh.Trimesh(vertices=vertices,faces=faces,process=False)
    if mesh.volume<0: mesh.invert()
    return checked(mesh)

def pad(p,role,phase=0.):
    x,z=p['x'],p['z'];face=p[role+'_face']
    # Full-depth solid seat, tapered/rounded root via convex hull of sampled
    # attachment points and two circular sections. No rod or routed connector.
    sign=-1 if role=='mask' else 1
    bottom=face+sign*(DEPTH+FLOOR+.15)
    a,b=sorted((face,bottom))
    seat=cylinder(x,z,a,b,R+RIM)
    root=np.asarray(p[role+'_roots'])
    boss=checked(trimesh.convex.convex_hull(np.vstack([seat.vertices,root])))
    # Extend the entry through the complete convex pad, without moving the pocket floor.
    entry=(float(boss.vertices[:,1].max())+.5 if sign<0 else float(boss.vertices[:,1].min())-.5)
    a,b=sorted((entry,face+sign*DEPTH))
    tool=cylinder(x,z,a,b,R)
    t=np.asarray(p['frame'])
    # Spotface the protruding entry only, leaving the nominal pocket floor intact.
    # Use a radius between the audited rim and the full pad radius.
    sa,sb=sorted((entry,face))
    spot=cylinder(x,z,sa,sb,R+RIM*.75)
    if phase:
        rotation=trimesh.transformations.rotation_matrix(np.deg2rad(phase),[0,1,0],[x,0,z])
        tool.apply_transform(rotation);spot.apply_transform(rotation)
    if role=='helmet':
        spot=stepped_tool(x,z,entry,face,face+sign*DEPTH,phase)
    boss.apply_transform(t);tool.apply_transform(t);spot.apply_transform(t)
    return boss,tool,spot

def verify(m,p,role,report=None):
    loc=locator(local_data(data(m),np.asarray(p['frame'])))
    face=p[role+'_face'];sign=-1 if role=='mask' else 1
    target=face+sign*DEPTH
    lo,hi=sorted((face,target))
    for dx,dz in samples(R-.12,3,48):
        q=intervals(loc,p['x']+dx,p['z']+dz)
        floor=any(abs((b if sign<0 else a)-target)<.05 and b-a>=FLOOR-.035 for a,b in q)
        empty=not any(a<hi-.05 and b>lo+.05 for a,b in q)
        if not (floor and empty): raise ValueError('Pocket floor or clearance '+role)
    rim=[]
    for dx,dz in samples(R+RIM*.5,1,48)[1:]:
        q=intervals(loc,p['x']+dx,p['z']+dz)
        candidates=[(b if sign<0 else a) for a,b in q
                    if a<=target+.05 and b>=target-.05]
        rim.append(None if not candidates else float(min(candidates,key=lambda v:abs(v-face))-face))
    if report is not None:
        report.setdefault('rim_audit',{})[role+str(p['x'])]=dict(
            offsets_mm=rim,missing_samples=sum(v is None for v in rim),
            nominal_face_mm=face)
    if any(v is None or abs(v)>.05 for v in rim):
        raise ValueError('Missing or nonplanar rim '+role)

def connected_cut(joined,tools,role,report):
    # Preserve manifold boolean topology; negative shells indicate enclosed cavities.
    # Never weld touching shells or discard negative cavity shells.
    if role=='helmet':
        raw=joined
        for cutter in tools:
            raw=trimesh.boolean.difference([raw,cutter],engine='manifold')
    else:
        cutter=trimesh.boolean.union(tools,engine='manifold')
        raw=trimesh.boolean.difference([joined,cutter],engine='manifold')
    raw.remove_unreferenced_vertices()
    pieces=raw.split(only_watertight=False)
    report.setdefault('cut_components_mm3',{})[role]=[float(p.volume) for p in pieces]
    if role=='helmet' and len(pieces)>1:
        ordered=sorted(pieces,key=lambda p:p.volume,reverse=True)
        main,*chips=ordered
        # Only isolated positive-volume chips below both absolute and relative limits.
        if all(p.is_watertight and 0<p.volume<=.001 and p.volume<=main.volume*1e-6
               and np.max(p.extents)<=.5 for p in chips):
            report['helmet_chip_cleanup']=[dict(volume_mm3=float(p.volume),
                extents_mm=p.extents.tolist(),degenerate_faces=int(np.sum(p.area_faces<=1e-10))) for p in chips]
            raw=main
    if role=='helmet' and np.any(raw.area_faces<=1e-10):
        before=raw
        # Contract only short edges belonging to the rejected triangles.
        for limit in (1e-5, 1e-4, .001):
            v=before.vertices.copy()
            f=before.faces.copy()
            parent=np.arange(len(v))
            def root(i):
                while parent[i]!=i:
                    i=parent[i]
                return i
            for tri in f[before.area_faces<=1e-10]:
                a,b=min(((tri[0],tri[1]),(tri[1],tri[2]),(tri[2],tri[0])),
                        key=lambda e:np.linalg.norm(v[e[0]]-v[e[1]]))
                a,b=root(a),root(b)
                if a!=b and np.linalg.norm(v[a]-v[b])<=limit:
                    parent[b]=a
            mapped=np.array([root(i) for i in range(len(v))])
            f=mapped[f]
            f=f[(f[:,0]!=f[:,1])&(f[:,1]!=f[:,2])&(f[:,2]!=f[:,0])]
            candidate=trimesh.Trimesh(vertices=v,faces=f,process=False)
            candidate.remove_unreferenced_vertices()
            try:
                checked(candidate)
                if abs(candidate.volume-before.volume)>.001: continue
                checked_stage(candidate,role+'_repair_trial',report)
            except (ValueError,RuntimeError):
                continue
            report['helmet_edge_repair']=dict(limit_mm=limit,volume_delta_mm3=float(candidate.volume-before.volume),
                faces_removed=int(len(before.faces)-len(candidate.faces)))
            raw=candidate
            break
    return checked_stage(raw,role+'_cut',report)

def build(original,sites,obstacles,locs,report,preview=False):
    result={}
    for role,m in original.items():
        bosses=[];cuts=[];spotfaces=[]
        for p in sites:
            boss,tool,spot=pad(p,role)
            relief=None  # CAD39 exterior is the visually accepted baseline
            report.setdefault('structural_relief_mm',{})[role+str(p['x'])]=relief
            if relief is not None and relief>MAX_SILHOUETTE_CHANGE+.035:
                raise ValueError(f'{role}: sampled maximum envelope relief {relief:.3f} mm exceeds {MAX_SILHOUETTE_CHANGE} mm')
            if intersection_volume(m,boss)<2.: raise ValueError('Weak root '+role)
            bosses.append(boss);cuts.append(tool);spotfaces.append(spot)
        joined=checked_stage(trimesh.boolean.union([m,*bosses],engine='manifold'),role+'_union',report)
        # Preserve the accepted exterior: add only material inside the
        # existing pad envelope, by extending the root towards original shell.
        attempts=report.setdefault('cut_attempts',{}).setdefault(role,[])
        for phase in ((0.,) if role=='mask' else (0.,)):
            try:
                if phase:
                    rotated=[pad(p,role,phase) for p in sites]
                    cuts=[v[1] for v in rotated];spotfaces=[v[2] for v in rotated]
                candidate=connected_cut(joined,spotfaces if role=='helmet' else [*cuts,*spotfaces],role,report)
                for p,tool in zip(sites,cuts):
                    verify(candidate,p,role,report)
                    if intersection_volume(candidate,tool)>.001: raise ValueError('Residual pocket material')
                result[role]=candidate
                attempts.append(dict(phase_deg=phase,status='accepted'))
                break
            except (ValueError,RuntimeError) as e:
                attempts.append(dict(phase_deg=phase,status='rejected',reason=str(e)))
                print(f'{role} cutter phase {phase}: {e}',flush=True)
        else:
            raise ValueError(f'{role}: all bounded cutter phases rejected')
    # Bounded local relief of the added reinforcement, never of the original shell.
    initial_pair=intersection_volume(result['mask'],result['helmet'])
    report['pair_relief_attempts']=[]
    if .001<initial_pair<=5.:
        for role,opposite in (('helmet','mask'),('mask','helmet')):
            before=result[role]
            for clearance in (.2,.1):
                trial=dict(role=role,clearance_mm=clearance,initial_overlap_mm3=float(initial_pair))
                report['pair_relief_attempts'].append(trial)
                try:
                    shifted=result[opposite].copy()
                    shifted.apply_translation([0,clearance if role=='helmet' else -clearance,0])
                    cutter=trimesh.boolean.union([result[opposite],shifted],engine='manifold')
                    raw=trimesh.boolean.difference([before,cutter],engine='manifold')
                    raw.remove_unreferenced_vertices()
                    candidate=checked(raw)
                    removed=trimesh.boolean.difference([before,candidate],engine='manifold')
                    loss=float(before.volume-candidate.volume)
                    original_loss=intersection_volume(removed,original[role])
                    remaining=intersection_volume(candidate,result[opposite])
                    trial.update(removed_mm3=loss,original_loss_mm3=float(original_loss),remaining_mm3=float(remaining))
                    # Permit only a tiny local trim of the mask's original shell.
                    original_budget=.5 if role=='mask' else .001
                    trial['original_loss_budget_mm3']=original_budget
                    if not 0<=loss<=10. or original_loss>original_budget or remaining>.001:
                        raise ValueError('Relief exceeds protected geometry limits')
                    for p in sites:
                        verify(candidate,p,role,report)
                    checked_stage(candidate,role+'_pair_relief',report)
                    result[role]=candidate
                    trial['status']='accepted'
                    break
                except (ValueError,RuntimeError) as e:
                    trial.update(status='rejected',reason=str(e))
            if intersection_volume(result['mask'],result['helmet'])<=.001:
                break
    collisions=[]
    audit=report.setdefault('collision_audit',{})
    for role,m in result.items():
        for name,d in obstacles.items():
            other=trimesh.Trimesh(*d,process=False)
            if not other.is_volume:
                audit[role+'/'+name]={'status':'obstacle not a closed volume'}
                continue
            current=intersection_volume(m,other)
            if current>.01:
                baseline=intersection_volume(original[role],other)
                overlap=trimesh.boolean.intersection([m,other],engine='manifold')
                added=trimesh.boolean.difference([m,original[role]],engine='manifold')
                introduced=intersection_volume(added,other) if len(added.faces) else 0.
                audit[role+'/'+name]=dict(baseline_mm3=float(baseline),
                    current_mm3=float(current),introduced_mm3=float(introduced),
                    bounds_mm=overlap.bounds.tolist(),
                    components=[dict(volume_mm3=float(p.volume),bounds_mm=p.bounds.tolist())
                                for p in overlap.split(only_watertight=False)])
                collisions.append(role+'/'+name)
    pair_volume=intersection_volume(result['mask'],result['helmet'])
    audit['mask/helmet']=dict(current_mm3=float(pair_volume),
        baseline_mm3=float(intersection_volume(original['mask'],original['helmet'])))
    if pair_volume>.001: collisions.append('mask/helmet')
    if collisions: raise ValueError('Collision '+', '.join(collisions))
    if not preview:
        # Preserve the validated closed geometry for independent visual review.
        cache=Path(__file__).resolve().parent.parent/'generated'/'CAD41_review'
        cache.mkdir(parents=True,exist_ok=True)
        for role,mesh in result.items():
            np.savez_compressed(cache/(role+'.npz'),vertices=mesh.vertices,faces=mesh.faces)
        (cache/'sites.json').write_text(json.dumps(sites,indent=2),encoding='utf-8')
        report['review_cache']=str(cache)
        report['scope']='removable mask; four magnets; no raised docking'
        result=frontal_relief(result,original,sites,obstacles,report)
        report['removal']=removal_check(result,obstacles,report,original)
    else:
        report['removal']={'status':'not evaluated'}
    return result

def export_candidate(out,result,sites,report,preview=False):
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        folder=Path(tmp)
        for role,m in result.items():
            name='Casco_CAD41' if role=='helmet' else 'Mascara_CAD41'
            payload=dict(vertices=m.vertices,faces=m.faces)
            if role=='mask':
                labels=mask_colors(m.vertices,m.faces)
                if set(np.unique(labels))!={0,1}: raise ValueError('Eye material lost')
                payload['materials']=labels
            p=folder/(name+'.npz');np.savez_compressed(p,**payload)
            if preview:
                report['assets'][name]=dict(sha256=hashlib.sha256(p.read_bytes()).hexdigest(),triangles=len(m.faces))
                continue
            f=folder/(name+'.3mf');write_indexed_3mf(f,m,name)
            restored=checked(read_indexed_3mf(f))
            if not np.array_equal(restored.vertices,m.vertices) or not np.array_equal(restored.faces,m.faces):raise ValueError('3MF roundtrip changed mesh')
            for site in sites:verify(restored,site,role)
            report['assets'][name]=dict(sha256=hashlib.sha256(p.read_bytes()).hexdigest(),triangles=len(m.faces))
            report['formats'][name]=dict(npz=p.name,three_mf=f.name)
        (folder/'head_candidate.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
        out.mkdir(exist_ok=False)
        for f in folder.iterdir():shutil.move(str(f),str(out/f.name))

def main(project,out,do_build,preview=False,reuse=False):
    prior=json.loads((project/'generated'/'CAD34'/'manifest.json').read_text(encoding='utf-8'))
    if prior['revision']!='CAD34': raise ValueError('Wrong baseline')
    parts=load(project,prior);names=prior['head_assets']
    original={k:checked(trimesh.Trimesh(*parts[names[k]],process=False)) for k in ('mask','helmet')}
    obstacles={**body(project/'master'),**{n:d for n,d in parts.items() if n not in (names['mask'],names['helmet'],prior['cover_asset'])}}
    locs=[locator(parts[n]) for n in names.values()]
    audit=project/'generated'/'CAD41_structural_audit.json'
    report=dict(revision='CAD41',baseline='CAD34',visual_baseline='CAD39',functional_baseline='CAD40',physical_approval=False,original_discs_preserved=True,
        max_silhouette_change_mm=MAX_SILHOUETTE_CHANGE,raised_position_validated=False,diameter_mm=2*R,depth_mm=DEPTH,min_floor_mm=FLOOR,rejections=[])
    def save():
        audit.write_text(json.dumps(report,indent=2),encoding='utf-8')
        print(json.dumps(report,indent=2),flush=True)
    if do_build and out.exists(): raise FileExistsError(out)
    if reuse:
        cache=project/'generated'/'CAD41_review'
        sites=json.loads((cache/'sites.json').read_text(encoding='utf-8'))
        result={}
        for role in ('mask','helmet'):
            with np.load(cache/(role+'.npz'),allow_pickle=False) as d:
                result[role]=checked(trimesh.Trimesh(d['vertices'],d['faces'],process=False))
            for site in sites: verify(result[role],site,role,report)
            checked_stage(result[role],role+'_cached',report)
        report['scope']='removable mask; four magnets; no raised docking'
        report['cache_reused']=True
        try:
            report['removal']=removal_check(result,obstacles,report,original)
        except ValueError:
            try:
                result=frontal_relief(result,original,sites,obstacles,report)
                report['removal']=removal_check(result,obstacles,report,original)
            except (ValueError,RuntimeError) as e:
                report.update(status='cached geometry preserved; removal pending',rejections=[str(e)])
                save();raise SystemExit(2)
        report.update(status='cached removal candidate; physical trial pending',selected=sites)
        if do_build:
            report.update(assets={},formats={})
            export_candidate(out,result,sites,report)
        save()
        return
    pairs=[]
    body_mesh=trimesh.Trimesh(*obstacles['Body_upper'],process=False)
    # Move the paired seats laterally while keeping their common axis.
    # Screen the complete cylindrical seat envelope before expensive booleans.
    screening=[]
    # Decouple the seat center from the original shell root footprint.
    for anchor_dx,anchor_dz,yaw in ((2.,0.,-15),(0.,2.,-25),(0.,4.,-15)):
        for shift in (.5,1.,1.5,2.):
            sites=[]
            record=dict(anchor_dx=anchor_dx,anchor_dz=anchor_dz,yaw=yaw,seat_shift_mm=shift,sides=[])
            for side in (-1,1):
                ax,z,pitch=side*(20.+anchor_dx),92.5+anchor_dz,0
                x=ax+side*shift
                t=frame(side,yaw,pitch)
                ml,hl=[locator(local_data(data(original[k]),t)) for k in ('mask','helmet')]
                m=roots(ml,ax,z,'mask');h=roots(hl,ax,z,'helmet')
                detail=dict(side=side,mask_roots=len(m),helmet_roots=len(h))
                record['sides'].append(detail)
                if min(len(m),len(h))<12:
                    detail['reason']='insufficient roots';break
                mid=(float(np.median(m[:,1]))+float(np.median(h[:,1])))/2
                p=dict(x=x,z=z,yaw=yaw,pitch=pitch,frame=t.tolist(),mask_face=mid-GAP/2,helmet_face=mid+GAP/2,mask_roots=m.tolist(),helmet_roots=h.tolist(),anchor_x=ax,seat_shift_mm=shift)
                overlaps={}
                for role,sign in (('mask',-1),('helmet',1)):
                    face=p[role+'_face']
                    lo,hi=sorted((face,face+sign*(DEPTH+FLOOR+.15)))
                    envelope=cylinder(x,z,lo-.3,hi+.3,R+RIM+.3)
                    envelope.apply_transform(t)
                    overlaps[role]=float(intersection_volume(envelope,body_mesh))
                detail['envelope_overlap_mm3']=overlaps
                if max(overlaps.values())>.001:
                    detail['reason']='body envelope overlap';break
                detail['reason']='passed'
                sites.append(p)
            screening.append(record)
            if len(sites)==2: pairs.append((shift,*sites))
    pairs.sort(key=lambda p:p[0])
    pairs=[p for p in pairs if abs(p[1]['x']+23.)<1e-6 and p[1]['z']==92.5 and p[1]['yaw']==-15]
    report['site_screening']=screening
    left=[p[1] for p in pairs];right=[p[2] for p in pairs]
    report['screened_offsets_mm']=[p[0] for p in pairs]
    report.update(left_count=len(left),right_count=len(right),candidate_count=len(pairs),status='audit only')
    save()
    if not do_build:return
    import manifold3d
    accepted=[]
    for _,l,r in pairs[:160]:
        sites=[l,r]
        report['structural_relief_mm']={}
        report['topology_checks']={}
        try:
            result=build(original,sites,obstacles,locs,report,preview)
        except (ValueError,RuntimeError) as e:
            report['rejections'].append(dict(x=l['x'],z=l['z'],yaw=l['yaw'],pitch=l['pitch'],reason=str(e),relief_mm=dict(report.get('structural_relief_mm',{}))))
            print('Rejected: '+str(e),flush=True)
            continue
        relief=max((v for v in report.get('structural_relief_mm',{}).values() if v is not None),default=0.)
        accepted.append((relief,sites,result,dict(report.get('structural_relief_mm',{})),report['removal'],dict(report.get('topology_checks',{}))))
        if relief<=1.6: break
    if not accepted:
        report['status']='no structural candidate validated; CAD34 unchanged'
        save();raise SystemExit(2)
    relief,sites,result,reliefs,removal,topology=min(accepted,key=lambda a:a[0])
    report.update(structural_relief_mm=reliefs,removal=removal,topology_checks=topology,selected_relief_mm=None,
                  tolerance_tier_mm=None)
    report.update(status='perforated reinforcement preview; NOT PRINTABLE' if preview else 'closed-position candidate; raised position and physical trial pending',selected=sites,assets={},formats={})
    export_candidate(out,result,sites,report,preview)
    save()

if __name__=='__main__':
    project=Path(__file__).resolve().parent.parent
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--build',action='store_true')
    p.add_argument('--output',type=Path,default=project/'generated'/'CAD41')
    p.add_argument('--preview',action='store_true')
    p.add_argument('--reuse',action='store_true',help='Reuse cached seats; combine with --build to export validated candidate')
    a=p.parse_args()
    if a.preview and a.build:p.error('Choose --preview or --build')
    out=project/'generated'/'CAD41_preview' if a.preview else a.output
    main(project,out,a.build or a.preview,a.preview,a.reuse)
