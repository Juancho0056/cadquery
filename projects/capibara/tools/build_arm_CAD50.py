"""CAD50: common anatomical U-shell, split after construction. Visual prototype only."""
import argparse,json
from pathlib import Path
import numpy as np
import cadquery as cq
import trimesh
from cad07_body_reference import body
from build_arm_CAD12 import build_wrist,build_gold,build_shoulder,refine,raycheck
from build_glove_CAD13 import build as glove
from build_arm_CAD47 import mesh
from build_torso_CAD25 import grid
from build_arm_union_CAD06 import BODY_MOUTH,BODY_NORMAL
from build_shoulder_CAD11 import seats

# Shared sections, not independent cavities. X is lateral, +X opens toward torso.
Z=[29,33,38,43,48,53,58,63,68,71]
# Inboard sampling boundary follows the arm/torso junction; editable independently.
LIMIT=[-38,-36,-34,-32,-30,-29,-28,-27,-26,-25]
CLEARANCE=.65
WALL=2.4
SEAMS=[39.6,61.4]
GAP=.4
OVERLAP=3.0
NEST_CLEARANCE=.35
RED_WALL=2.0
def wire(z,pts):
    return cq.Workplane('XY',origin=(0,0,z)).polyline(pts).close().val()
def loft(rows):
    return cq.Solid.makeLoft([wire(z,p) for z,p in rows],ruled=True)
def box(x0,x1,y0,y1,z0,z1):
    return cq.Solid.makeBox(x1-x0,y1-y0,z1-z0,cq.Vector(x0,y0,z0))
def cylinder(p,d,r,h):
    return cq.Solid.makeCylinder(r,h,cq.Vector(*p),cq.Vector(*d))
def profiles(meshes):
    outer=[];inner=[];report=[]
    for z,limit in zip(Z,LIMIT):
        sections=[m.section(plane_origin=[0,0,z],plane_normal=[0,0,1]) for m in meshes]
        loops=[loop for sec in sections if sec is not None for loop in sec.discrete]
        # Clip section segments at the inboard boundary, not just vertices.
        pts=[]
        for loop in loops:
            for a,b in zip(loop[:-1],loop[1:]):
                if a[0]<=limit:pts.append(a)
                if (a[0]-limit)*(b[0]-limit)<0:
                    pts.append(a+(b-a)*(limit-a[0])/(b[0]-a[0]))
        if len(pts)<3:
            report.append(dict(z=z,inboard=limit,missing=True))
            continue
        p=np.asarray(pts);x=float(p[:,0].min())-CLEARANCE
        y0=float(p[:,1].min())-CLEARANCE;y1=float(p[:,1].max())+CLEARANCE
        # Conservative rectangular cavity with bevels outside, not inside.
        inner.append((z,[(x,y0),(limit+8,y0),(limit+8,y1),(x,y1)]))
        a=x-WALL;b=y0-WALL;d=y1+WALL;e=limit
        outer.append((z,[(a,b+1),(a+1,b),(e,b),(e,d),(a+1,d),(a,d-1)]))
        report.append(dict(z=z,x=x,ymin=y0,ymax=y1,inboard=limit))
    if len(outer)<3:raise ValueError('Insufficient measured lateral sections: '+str(report))
    # Trim the shell to measured anatomy; do not invent missing end sections.
    if any(q.get('missing') for q in report if outer[0][0]<q['z']<outer[-1][0]):
        raise ValueError('Missing intermediate anatomical section: '+str(report))
    missing=[q for q in report if q.get('missing')]
    report=[q for q in report if not q.get('missing')]
    # End profiles are provisional design references, not measured anatomy.
    ends={29:(-47.4,-5.2,5.2,-29),33:(-49.2,-7.5,7.5,-29),
          63:(-46,-9.8,9.8,-31),68:(-44,-8,8,-31),71:(-43,-7,7,-31)}
    for q in missing:
        z=q['z']
        if z not in ends:raise ValueError('No end design profile '+str(z))
        x,y0,y1,limit=ends[z]
        inner.append((z,[(x,y0),(limit+8,y0),(limit+8,y1),(x,y1)]))
        a=x-WALL;b=y0-WALL;d=y1+WALL;e=limit
        outer.append((z,[(a,b+1),(a+1,b),(e,b),(e,d),(a+1,d),(a,d-1)]))
        report.append(dict(z=z,x=x,ymin=y0,ymax=y1,inboard=limit,source='provisional end design'))
    outer.sort(key=lambda q:q[0]);inner.sort(key=lambda q:q[0]);report.sort(key=lambda q:q['z'])
    # Extend cutter beyond both end faces.
    inner=[(inner[0][0]-1,inner[0][1])]+inner+[(inner[-1][0]+1,inner[-1][1])]
    core=loft(outer).cut(loft(inner)).clean()
    def expanded(extra):
        rows=[]
        for q in report:
            a=q['x']-WALL-extra;b=q['ymin']-WALL-extra
            d=q['ymax']+WALL+extra;e=q['inboard']
            rows.append((q['z'],[(a,b+1),(a+1,b),(e,b),(e,d),(a+1,d),(a,d-1)]))
        return loft(rows)
    # Red shell surrounds the gold core with an independent assembly clearance.
    red=expanded(NEST_CLEARANCE+RED_WALL).cut(expanded(NEST_CLEARANCE)).clean()
    # Outside the overlap, red also carries the common anatomical inner wall.
    bridge=expanded(NEST_CLEARANCE+RED_WALL).cut(loft(inner)).clean()
    return core,red,bridge,report,missing

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--build',action='store_true');args=p.parse_args()
    project=Path(__file__).resolve().parent.parent;out=project/'generated/CAD50_nested'
    if out.exists():raise FileExistsError(out)
    refs=body(project/'master');v,f=refs['Body_upper']
    shell,red,bridge,sections,missing=profiles([trimesh.Trimesh(*refs[k],process=False) for k in ('Body_upper','Hand_L')])
    print('Construction sections:',json.dumps(sections),flush=True)
    print('Missing end sections:',json.dumps(missing),flush=True)
    old={k:refine(k,b()) for k,b in [('wrist',build_wrist),('gold',build_gold),('shoulder',build_shoulder)]}
    # Preserve the original functional connectors locally, not the old cavities.
    defs={'wrist':[([-58.45,-.5,35.5],[1,0,0],5.2,6),([-44.5,-7.5,38.5],[0,0,-1],5.1,10),([-49,0,25.15],[.175,0,1],9,6)],
          'gold':[(BODY_MOUTH,BODY_NORMAL,5.2,6),([-44.5,-7.5,38.7],[0,0,1],5.1,6),([-37,-3.5,60.5],[0,0,-1],5.1,6)],
          'shoulder':[(p,-np.asarray(d),r+.8,h+1) for _,p,d,r,h in seats()]}
    keep={};tools={}
    for k,rows in defs.items():
        volumes=[]
        for p,d,r,h in rows:
            d=np.asarray(d,dtype=float);d/=np.linalg.norm(d);p=np.asarray(p)
            volumes.append(cylinder(p-.5*d,d,r,h+1))
        tools[k]=volumes
        keep[k]=[old[k].intersect(t) for t in volumes]
    spans={'wrist':(28,SEAMS[0]),'gold':(SEAMS[0]-OVERLAP,SEAMS[1]+OVERLAP),'shoulder':(SEAMS[1],72)}
    def clip(s,a,b):return s.intersect(box(-80,0,-40,40,a,b))
    blanks={'gold':clip(shell,*spans['gold']),
            'wrist':clip(red,*spans['wrist']).fuse(clip(shell,28,SEAMS[0]-OVERLAP-GAP)),
            'shoulder':clip(red,*spans['shoulder']).fuse(clip(shell,SEAMS[1]+OVERLAP+GAP,72))}
    # Bridge the radial clearance only beyond the gold ends, using a continuous band.
    # The band is a full U-section, not a set of independent pads.
    for k,a,b in [('wrist',SEAMS[0]-OVERLAP-GAP-1,SEAMS[0]-OVERLAP-GAP),
                  ('shoulder',SEAMS[1]+OVERLAP+GAP,SEAMS[1]+OVERLAP+GAP+1)]:
        band=clip(red.fuse(shell).fuse(bridge),a,b)
        blanks[k]=blanks[k].fuse(band).clean()
    result={};report={'revision':'CAD50','physical_approval':False,'sections':sections,'missing_end_sections':missing,'nesting':{'overlap_mm':OVERLAP,'radial_clearance_mm':NEST_CLEARANCE,'red_wall_mm':RED_WALL},'parts':{},'status':'visual study only'}
    for k,(a,b) in spans.items():
        s=blanks[k]
        if not s.Solids():raise ValueError('Empty shell before connector operations: '+k)
        # Clear connector envelopes before restoring exact original connector material.
        for rows in tools.values():
            for t in rows:
                if s.Solids() and s.intersect(t).Volume()>1e-8:s=s.cut(t)
        for t in keep[k]:
            if t.Volume()>1e-7:s=s.fuse(t) if s.Solids() else t
        s=s.clean();result[k]=s
        report['parts'][k]={'solids':len(s.Solids()),'valid':s.isValid(),'volume_mm3':s.Volume()}
    lo=(-75,-25,18);shape=(201,201,241)
    forbidden=np.zeros(shape,dtype=bool)
    for v,f in refs.values():forbidden|=grid(v,f,lo,shape)
    for k,s in result.items():
        r=report['parts'][k]
        try:
            m=mesh(s);r['watertight']=bool(m.is_watertight);r['body_overlap']=int((grid(m.vertices,m.faces,lo,shape)&forbidden).sum())
            r['magnet_rays']=raycheck(k,mesh(old[k]),m)
        except Exception as e:r['validation_error']=str(e)
    result['glove']=glove()
    report['pair_overlap_mm3']={a+'/'+b:s.intersect(t).Volume() for a,s in result.items() for b,t in result.items() if a<b}
    report['limitations']=['Left prototype only','Section boundaries and seam planes provisional','No extraction or physical approval','Exterior styling deferred']
    print(json.dumps(report,indent=2))
    if args.build:
        out.mkdir(parents=True)
        (out/'study.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
        # Export explicitly labelled inspection geometry even when validation fails.
        cq.exporters.export(shell,str(out/'INSPECT_common_shell.step'))
        cq.exporters.export(red,str(out/'INSPECT_red_outer_shell.step'))
        for k,s in result.items():
            if k!='glove' and s.Volume()>0:
                cq.exporters.export(s,str(out/('INSPECT_'+k+'.step')))
                cq.exporters.export(s,str(out/('INSPECT_'+k+'.stl')),tolerance=.035,angularTolerance=.1)
if __name__=='__main__':main()
