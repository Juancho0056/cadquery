"""HS03: planar pelvic fascia panels on approved V5 mesh, millimetres."""
import argparse,json,subprocess,zipfile,re,hashlib
from pathlib import Path
import cadquery as cq
import numpy as np
import trimesh as tm
from shapely.geometry import Polygon,Point
from lxml import etree as E
from .measure import read_objects,locator,Q
from .validate import intersections
from .export import mesh_xml
C=np.array([.018711,1.2,0.])
SPECS=[(270,6.8,17.7,21.75,.70,.55),(225,4.7,17.8,21.85,.65,.50),(315,4.7,17.8,21.85,.65,.50)]
def polygon(w,z0,z1,b=.55):
    return np.array([(-w+b,z0),(w-b,z0),(w,z0+b),(w,z1-b),(w-b,z1),(-w+b,z1),(-w,z1-b),(-w,z0+b)])
def construct_panel(base,spec):
    angle,w,z0,z1,rise,bevel=spec
    a=np.deg2rad(angle);d=np.array([np.cos(a),np.sin(a),0.]);t=np.array([-d[1],d[0],0.]);up=np.array([0.,0.,1.])
    p=polygon(w,z0,z1);poly=Polygon(p);loc=locator(base.vertices,base.faces)
    samples=list(p)+[(u,z) for u in np.linspace(-w,w,35) for z in np.linspace(z0,z1,19) if poly.covers(Point(u,z))]
    result=[]
    for u,z in samples:
        h=intersections(loc,C+t*u+up*z,d)
        if len(h)<4:raise ValueError(('unresolved wall',angle,u,z,h))
        result.append((u,z,h[-1],h[-2]))
    s=np.array(result);A=np.c_[s[:,0],s[:,1]-20,np.ones(len(s))];co=np.linalg.lstsq(A,s[:,2],rcond=None)[0];res=s[:,2]-A@co
    lower=float(res.min()-.24);upper=float(res.max()+rise)
    base_gap=float(np.min(A@co+lower-s[:,3]));assert base_gap>.65,(angle,base_gap)
    def wire(q,offset):
        r=np.c_[q[:,0],q[:,1]-20,np.ones(len(q))]@co+offset
        v=C+q[:,0,None]*t+q[:,1,None]*up+r[:,None]*d
        return cq.Wire.makePolygon([cq.Vector(*a) for a in v],close=True)
    q=polygon(w-bevel,z0+bevel,z1-bevel,.40)
    sh=cq.Solid.makeLoft([wire(p,lower),wire(p,upper-.70),wire(q,upper)],ruled=True).clean()
    assert sh.isValid() and len(sh.Solids())==1
    return sh,{'angle_deg':angle,'samples':len(s),'min_base_to_inner_mm':base_gap,'max_crown_above_old_mm':float(upper-res.min()),'crown_plane':co.tolist(),'crown_offset':upper,'planar_faces':sum(f.geomType()=='PLANE' for f in sh.Faces())}
def build(source,out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    v,f=read_objects(source)[9];base=tm.Trimesh(v,f,process=False);assert base.is_volume
    base.export(out/'base_v5.stl');shapes=[];metrics=[]
    for i,spec in enumerate(SPECS):
        shape,stats=construct_panel(base,spec);shapes.append(shape);metrics.append(stats);print(stats,flush=True);cq.exporters.export(shape,str(out/f'plate_{i}.stl'),tolerance=.01,angularTolerance=.08)
    cq.exporters.export(cq.Compound.makeCompound(shapes),str(out/'placas_exteriores_HS03.step'))
    (out/'union.scad').write_text('union(){\nimport("base_v5.stl",convexity=10);\n'+''.join(f'import("plate_{i}.stl",convexity=10);\n' for i in range(len(shapes)))+'}\n')
    p=subprocess.run(['openscad','-o','pelvis.stl','union.scad'],cwd=out,capture_output=True,text=True,check=True);(out/'csg.log').write_text(p.stdout+p.stderr)
    mesh=tm.load(out/'pelvis.stl');assert mesh.is_volume and len(mesh.split())==1
    report={'source_sha256':hashlib.sha256(Path(source).read_bytes()).hexdigest(),'panels':metrics,'base_volume_mm3':base.volume,'volume_mm3':mesh.volume,'watertight':mesh.is_watertight,'components':len(mesh.split()),'bounds':mesh.bounds.tolist()}
    (out/'build.json').write_text(json.dumps(report,indent=2));return mesh
def export(source,out,mesh):
    out=Path(out)
    with zipfile.ZipFile(source) as z:data=z.read('3D/3dmodel.model');ct=z.read('[Content_Types].xml');rels=z.read('_rels/.rels')
    def save(path,xml):
        with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED) as z:z.writestr('[Content_Types].xml',ct);z.writestr('_rels/.rels',rels);z.writestr('3D/3dmodel.model',xml)
        with zipfile.ZipFile(path) as z:assert z.testzip() is None
    ns='http://schemas.microsoft.com/3dmanufacturing/core/2015/02';pat=rb'(<object id="9"[^>]*>)<mesh>.*?</mesh>(</object>)'
    me=E.tostring(mesh_xml(mesh),encoding='UTF-8').replace(b' xmlns:ns0="'+ns.encode()+b'"',b'').replace(b'ns0:',b'')
    updated,n=re.subn(pat,lambda a:a.group(1)+me+a.group(2),data,count=1,flags=re.S);assert n==1
    assert re.sub(pat,b'',updated,flags=re.S)==re.sub(pat,b'',data,flags=re.S)
    save(out/'Capibara_IronMan_HS03_montaje.3mf',updated)
    pr=mesh.copy();pr.apply_transform(tm.transformations.rotation_matrix(np.pi,[1,0,0]));pr.apply_translation(-pr.bounds[0]);pr.export(out/'Carcasa_pelvica_HS03.stl')
    root=E.Element(Q('model'),nsmap={None:ns},unit='millimeter');r=E.SubElement(root,Q('resources'));mat=E.SubElement(r,Q('basematerials'),id='100');E.SubElement(mat,Q('base'),name='Pelvis HS03',displaycolor='#B81E2AFF');o=E.SubElement(r,Q('object'),id='1',type='model',name='Pelvis HS03',pid='100',pindex='0');o.append(mesh_xml(pr));b=E.SubElement(root,Q('build'));E.SubElement(b,Q('item'),objectid='1',transform='1 0 0 0 1 100 100 0');save(out/'Carcasa_pelvica_HS03.3mf',E.tostring(root,encoding='UTF-8',xml_declaration=True))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source');p.add_argument('output');a=p.parse_args();m=build(a.source,a.output);export(a.source,a.output,m)
