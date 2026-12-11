"""Read-only measurement of magnetic interfaces in local body coordinates (mm)."""
import argparse,json,hashlib
from pathlib import Path
import numpy as np
from shapely.geometry import Polygon,box
from scipy.optimize import least_squares
from .audit import read_plate
from .interfaces import InterfaceFrame
from .body_frames import arm_frames
TORSO=[('front_left',29.257,7.988,22.5,-1),('front_right',53.024,7.988,22.5,-1),('rear_left',30.89,59.53,24.9,1),('rear_right',51.39,59.53,24.9,1),('rear_lower',41.146,59.662,7.4,1)]
U=np.array([1.,0,0]);Y=np.array([0.,1,0]);Z=np.array([0.,0,1])
def sections(mesh,t,values,u,n):
    paths=mesh.section_multiplane([0,0,0],t,values)
    result=[]
    for p in paths:
        if p is None:result.append([]);continue
        world=[np.c_[l,np.zeros(len(l)),np.ones(len(l))]@p.metadata['to_3D'].T for l in p.discrete]
        result.append([Polygon(np.c_[l[:,:3]@u,l[:,:3]@n]).buffer(0) for l in world if len(l)>3])
    return result

def channel(label,u,n,t,xy,end,sign,levels,polys):
    samples=[]
    for s,ps in zip(levels,polys):
        if not end-4.5<=s<=end+.3:continue
        q=[p for p in ps if .02<p.area<40 and np.linalg.norm(np.array(p.centroid.coords[0])-xy)<2.0]
        if len(q)==1:
            a,b,c,d=q[0].bounds;samples.append((s,(a+c)/2,(b+d)/2,c-a,d-b))
    a=np.array(samples);assert len(a)>10,(label,len(a))
    v=a[(a[:,3]>1.)&(a[:,3]<5.9)];assert len(v)>=4,label
    fit=least_squares(lambda z:(v[:,0]-z[0])**2+(v[:,3]/2)**2-3.1**2,[end-3.1],bounds=([end-4],[end-2]))
    center=float(fit.x[0]);straight=a[a[:,0]<center-.1];assert len(straight)>2,label
    x,y=np.median(straight[:,1:3],axis=0)
    start=46. if label=='head_front' else .1
    checks=[];solids=[]
    for s,ps in zip(levels,polys):
        if not start<=s<=center+3.:continue
        solid=Polygon()
        for p in ps:solid=solid.symmetric_difference(p)
        solids.append((s,solid,bool(ps)))
    for offset in np.arange(0,3.01,.05):
        c=center-offset;overlap=0.;count=0;missing=0;worst=None
        for s,solid,valid in solids:
            if s>c+3.:continue
            if not valid:missing+=1;continue
            half=3. if s<=c else np.sqrt(max(0.,9-(s-c)**2))
            area=box(x-half,y-1.35,x+half,y+1.35).intersection(solid).area
            if area>overlap:overlap=area;worst=float(s)
            count+=1
        checks.append(dict(offset_mm=float(offset),sections=count,missing_sections=missing,max_overlap_mm2=float(overlap),worst_section_mm=worst))
        if overlap<1e-4 and missing==0:break
    final=checks[-1];passed=final['max_overlap_mm2']<1e-4 and final['missing_sections']==0
    chosen=center-final['offset_mm'] if passed else center
    best_attempt=final
    if not passed:final=checks[0]
    frame=InterfaceFrame(tuple(u*x+n*y+t*chosen),tuple(n*sign),tuple(t))
    return frame,dict(terminal_center_mm=center,candidate_center_mm=chosen,width_range_mm=[float(straight[:,3].min()),float(straight[:,3].max())],gap_range_mm=[float(straight[:,4].min()),float(straight[:,4].max())],fit_rms_mm2=float(np.sqrt(np.mean(fit.fun**2))),nominal_sweep=checks[0],candidate_sweep=final,last_attempt=best_attempt,sampled_sweep_pass=bool(passed),seat='CANDIDATE_NOT_PHYSICALLY_LOCATED')

def measure(source):
    parts=read_plate(source);m=parts[1];frames=arm_frames();reports={}
    levels=np.arange(.1,25.31,.15);polys=sections(m,Z,levels,U,Y)
    for label,x,y,end,sign in TORSO:frames[label],reports[label]=channel(label,U,Y,Z,(x,y),end,sign,levels,polys)
    t=np.array([0.,1,.859]);t/=np.linalg.norm(t);n=np.array([0.,-t[2],t[1]])
    levels=np.arange(46.,60.5,.15);polys=sections(m,t,levels,U,n)
    frames['head_front'],reports['head_front']=channel('head_front',U,n,t,(41.028,46.724),60.1,1,levels,polys)
    lower=[];levels=np.arange(5.,18.1,.25)
    for z,ps in zip(levels,sections(parts[2],Z,levels,U,Y)):
        for p in ps:
            if 28<p.area<33 and abs(p.centroid.x-31.51)<.5:lower.append(dict(z=float(z),center=list(p.centroid.coords[0]),diameters=[p.bounds[2]-p.bounds[0],p.bounds[3]-p.bounds[1]]))
    lower_report=[]
    for label,cy in [('lower_1',15.275),('lower_2',45.765)]:
        a=[q for q in lower if abs(q['center'][1]-cy)<1];assert a,label
        lower_report.append(dict(name=label,center_xy_mm=np.mean([q['center'] for q in a],axis=0).tolist(),sampled_z_range_mm=[a[0]['z'],a[-1]['z']],diameter_range_mm=[min(min(q['diameters']) for q in a),max(max(q['diameters']) for q in a)],seat='UNRESOLVED'))
    return frames,dict(source_sha256=hashlib.sha256(Path(source).read_bytes()).hexdigest(),upper_object_id=1,lower_object_id=2,frames={k:vars(v) for k,v in frames.items()},channel_checks=reports,lower_channels=lower_report,assembly_fit='NOT_RUN',magnetic_force='NOT_RUN',physical='NOT_RUN')

def export(source,out):
    import cadquery as cq
    out=Path(out);out.mkdir(parents=True,exist_ok=True);frames,report=measure(source)
    for name,f in frames.items():
        for kind,s in [('magnet',f.disk()),('slot_tool',f.slot(entry=max(7.,report['channel_checks'].get(name,{}).get('candidate_center_mm',0.)-(46. if name=='head_front' else 0.)+1.)))]:
            path=out/f'{name}_{kind}.step';cq.exporters.export(s,str(path));r=cq.importers.importStep(str(path)).val();assert r.isValid() and len(r.Solids())==1
    a=cq.Assembly(name='body_interfaces')
    for name,f in frames.items():a.add(f.disk(),name=name,color=cq.Color(.75,.78,.82))
    a.save(str(out/'body_magnets.step'))
    (out/'frames.json').write_text(json.dumps(report,indent=2));return report
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source');p.add_argument('output');a=p.parse_args();print(json.dumps(export(a.source,a.output),indent=2))
