"""HS05 articulated dorsal. Experimental; dimensions in mm; +Y rear, +Z up."""
import json,sys
from pathlib import Path
import cadquery as cq
import numpy as np
from scipy.interpolate import RegularGridInterpolator
from shapely.geometry import Polygon
from .measure import CX, OUTLINE
from .dorsal import wire, envelope, sample_polygon

MAIN=[(3.9,50.1),(12.1,51.0),(13.2,47.0),(12.0,42.3),(10.2,38.3),(6.5,39.6),(4.8,44.0)]
SIDE=[(15.1,46.5),(20.1,42.5),(19.5,39.0),(17.4,34.8),(15.1,31.5),(13.5,32.4),(14.0,38.5)]
SPINE=[(-1.6,49.0),(1.6,49.0),(2.0,42.1),(3.9,38.0),(2.4,35.2),(-2.4,35.2),(-3.9,38.0),(-2.0,42.1)]
R=2.65; PIN=1.25; BORE=1.45; FIX_BORE=1.325; AXIAL_GAP=.35; THICK=2.35

def vec(p):return cq.Vector(*map(float,p))
def cyl(r,l,p,u):return cq.Solid.makeCylinder(r,l,vec(p),vec(u))
def prism(points,d):return cq.Solid.extrudeLinear(wire(points),[],vec(d))
def basis_box(o,u,v,n,a,b,c,d,e,f):
    p=[o+u*x+v*y+n*e for x,y in [(a,c),(b,c),(b,d),(a,d)]]
    return prism(p,n*(f-e))
def fit_plane(points,ip,margin):
    s=sample_polygon(points); a=np.c_[s[:,0]-CX,s[:,1]-40,np.ones(len(s))]; yy=ip(s[:,::-1]); co=np.linalg.lstsq(a,yy,rcond=None)[0];co[2]+=max(0,float(np.max(yy-a@co)))+margin;return co
def xyz(p,co):
    x,z=p; return np.array([x,np.array([x-CX,z-40,1])@co,z])
def facet_base(ref):
    # Coarse independent exterior; fine measured surface is only the cavity tool.
    xs=np.array(ref['x']);zs=np.array(ref['z']);rear=np.array(ref['rear']);fine=RegularGridInterpolator((zs,xs),rear)
    x=xs[::2];z=np.r_[zs[::2],zs[-1]]; zz,xx=np.meshgrid(z,x,indexing='ij'); y=fine(np.c_[zz.ravel(),xx.ravel()]).reshape(zz.shape)
    coarse=RegularGridInterpolator((z,x),y); zz,xx=np.meshgrid(zs,xs,indexing='ij'); residual=rear-coarse(np.c_[zz.ravel(),xx.ravel()]).reshape(zz.shape); y+=max(0,float(residual.max()))+4.6
    outer=envelope(x,z,y);inner=envelope(xs,zs,rear)
    outline=prism([(a,-30,b) for a,b in OUTLINE],(0,85,0));return outer.intersect(outline).clean(),inner,RegularGridInterpolator((z,x),y)

def make_hinge(points,ip,name):
    p=np.array(points,float);co=fit_plane(p,ip,1.15)
    a,b=xyz(p[0],co),xyz(p[1],co)
    if a[0]>b[0]:a,b=b,a
    u=b-a;length=np.linalg.norm(u);u/=length
    down=np.array([0.,-co[1],-1.]);v=down-u*np.dot(down,u);v/=np.linalg.norm(v);n=np.cross(u,v);n/=np.linalg.norm(n)
    assert n[1]>0
    o=(a+b)/2
    o-=v*1.35
    world=np.array([xyz(q,co) for q in p]);uv=np.c_[(world-o)@u,(world-o)@v]
    uv[:,1]=np.maximum(uv[:,1],3.05)
    poly=Polygon(uv);assert poly.is_valid
    inset=poly.buffer(-.42,join_style=2);assert inset.geom_type=='Polygon'
    top=np.array(inset.exterior.coords[:-1])
    plate=prism([o+u*x+v*y+n*.10 for x,y in uv],n*THICK)
    plane=cq.Plane(origin=vec(o),xDir=vec(u),normal=vec(n));plate=cq.Workplane(plane).newObject([plate]).faces('>Z').edges().chamfer(.35).val()
    total=min(length+.6,9.4);fixed=1.65;moving=total-2*fixed-2*AXIAL_GAP;assert moving>=1.7,(name,total,moving)
    center=cyl(R,moving,o-u*moving/2,u)
    tongue=basis_box(o,u,v,n,-moving/2,moving/2,1.2,4.1,.1,2.1)
    moving_solid=plate.fuse(center,tongue).clean().cut(cyl(BORE,moving+.2,o-u*(moving/2+.1),u)).clean()
    accent=basis_box(o,u,v,n,-moving/2+.35,moving/2-.35,-.65,.65,2.30,3.0)
    moving_solid=moving_solid.cut(accent).clean()
    assert moving_solid.isValid() and len(moving_solid.Solids())==1,name
    fixed_parts=[]
    for start in (-total/2,total/2-fixed):
        barrel=cyl(R,fixed,o+u*start,u)
        foot=basis_box(o,u,v,n,start,start+fixed,-1.75,.4,-9.,0.)
        fixed_parts.append(barrel.fuse(foot).clean())
    bore=cyl(FIX_BORE,total+.6,o-u*(total/2+.3),u)
    shaft=cyl(PIN,total+1.55,o-u*(total/2+.15),u)
    head=cyl(1.95,.95,o-u*(total/2+1.10),u)
    pin=shaft.fuse(head).clean()
    cap_start=o+u*(total/2+.15);cap=cyl(1.95,1.55,cap_start,u).cut(cyl(1.20,1.25,cap_start,u)).clean()
    return dict(name=name,o=o,u=u,v=v,n=n,plate=moving_solid,fixed=fixed_parts,bore=bore,pin=pin,cap=cap,total=total,moving=moving)

def build(ref):
    base,inner,ip=facet_base(ref);hinges=[]
    for sign in (-1,1):
        for name,pts in [('main',MAIN),('side',SIDE)]:
            hinges.append(make_hinge([(CX+sign*x,z) for x,z in pts],ip,f'{name}_{"L" if sign<0 else "R"}'))
    p=np.array([(CX+x,z) for x,z in SPINE]);co=fit_plane(p,ip,.8);outer=prism([xyz(q,co)-[0,8,0] for q in p],(0,8,0));base=base.fuse(outer,*[s for h in hinges for s in h['fixed']]).clean();base=base.cut(inner).clean()
    for h in hinges:
        o,u=h['o'],h['u']; length=h['moving']+.30
        base=base.cut(cyl(R+.30,length,o-u*length/2,u),h['bore']).clean()
        end=h['total']/2+.09
        base=base.cut(cyl(2.15,2.2,o+u*end,u),cyl(2.15,2.2,o-u*end,-u)).clean()
    for mag in ref['magnets']:
        c=np.array(mag['center']);n=np.array(mag['normal']);base=base.cut(cyl(3.4,4.9,c-2*n,n)).clean()
    assert base.isValid() and len(base.Solids())==1,(base.isValid(),len(base.Solids()))
    return base,hinges

def posed(h,angle):return h['plate'].rotate(vec(h['o']),vec(h['o']+h['u']),angle)

def main():
    ref=json.loads(Path(sys.argv[1]).read_text());out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True);base,hs=build(ref)
    parts={'base':base,**{h['name']:h['plate'] for h in hs},**{h['name']+'_pin':h['pin'] for h in hs},**{h['name']+'_cap':h['cap'] for h in hs}}
    for name,s in parts.items():
        assert s.isValid() and len(s.Solids())==1,name
        cq.exporters.export(s,str(out/(name+'.step')));cq.exporters.export(s,str(out/(name+'.stl')),tolerance=.025,angularTolerance=.12)
    checks=[]
    for h in hs:
        for a in (0,15,30,45,60,75,90,100):
            s=posed(h,a);vol=s.intersect(base).Volume();others=max(s.intersect(k['plate']).Volume() for k in hs if k is not h);checks.append(dict(part=h['name'],angle=a,base_overlap=vol,other_closed_overlap=others));print(checks[-1],flush=True)
    for a in (0,45,90,100):
        for i,h in enumerate(hs):
            for k in hs[i+1:]:
                vol=posed(h,a).intersect(posed(k,a)).Volume();checks.append(dict(pair=[h['name'],k['name']],angle=a,overlap=vol))
    for h in hs:
        cq.exporters.export(posed(h,90),str(out/(h['name']+'_open.stl')),tolerance=.025,angularTolerance=.12)
    (out/'motion.json').write_text(json.dumps(checks,indent=2));(out/'hinges.json').write_text(json.dumps([{k:(v.tolist() if isinstance(v,np.ndarray) else v) for k,v in h.items() if k in ('name','o','u','v','n','total','moving')} for h in hs],indent=2))
if __name__=='__main__':main()
