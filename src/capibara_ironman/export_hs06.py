"""Export HS06 as one solid, with optional surface color metadata. Preserve HS03 assembly."""
import json,sys,zipfile
from pathlib import Path
import numpy as np
import trimesh as tm
from lxml import etree as E
from shapely import contains_xy
from shapely.geometry import Polygon,MultiPoint
from .measure import Q,CX,read_objects
from .export import mesh_xml
from .hs06 import OUTLINE

def gold_mask(mesh,panels):
    c=mesh.triangles_center;mask=np.zeros(len(c),bool)
    for p in panels:
        a,b,d=p['plane'];y=a*(c[:,0]-CX)+b*(c[:,2]-40)+d
        mask|=contains_xy(Polygon(p['footprint']).buffer(.015),c[:,0],c[:,2]) & (c[:,1]>=y-1.0) & (c[:,1]<=y+.03)
    return mask

def colored_mesh(m,mask,red,gold):
    me=mesh_xml(m)
    for i,t in enumerate(me.find(Q('triangles'))):
        idx=str(gold if mask[i] else red);t.set('pid','100');t.set('p1',idx);t.set('p2',idx);t.set('p3',idx)
    return me

def export(source,out):
    out=Path(out);m=tm.load(out/'dorsal.stl');assert m.is_volume and len(m.split())==1
    mask=gold_mask(m,json.loads((out/'panels.json').read_text()));assert 0<mask.sum()<len(mask)
    with zipfile.ZipFile(source) as z:root=E.fromstring(z.read('3D/3dmodel.model'));ct=z.read('[Content_Types].xml');rels=z.read('_rels/.rels')
    def save(path,r):
        with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED) as z:z.writestr('[Content_Types].xml',ct);z.writestr('_rels/.rels',rels);z.writestr('3D/3dmodel.model',E.tostring(r,encoding='UTF-8',xml_declaration=True))
        with zipfile.ZipFile(path) as z:assert z.testzip() is None
    res=root.find(Q('resources'));preserved=[E.tostring(res.find(f"{Q('object')}[@id='{i}']")) for i in range(1,10)];o=res.find(f"{Q('object')}[@id='10']");o.remove(o.find(Q('mesh')));o.set('pindex','8');o.append(colored_mesh(m,mask,8,0));assert preserved==[E.tostring(res.find(f"{Q('object')}[@id='{i}']")) for i in range(1,10)]
    save(out/'Capibara_IronMan_HS06_montaje.3mf',root)
    pr=m.copy();pr.apply_transform(tm.transformations.rotation_matrix(-np.pi/2,[1,0,0]));pr.apply_translation(-pr.bounds[0]);pr.export(out/'Armadura_dorsal_HS06.stl')
    ns='http://schemas.microsoft.com/3dmanufacturing/core/2015/02';r=E.Element(Q('model'),nsmap={None:ns},unit='millimeter');rr=E.SubElement(r,Q('resources'));mat=E.SubElement(rr,Q('basematerials'),id='100');E.SubElement(mat,Q('base'),name='Rojo',displaycolor='#B81E2AFF');E.SubElement(mat,Q('base'),name='Dorado',displaycolor='#E8B93EFF');ob=E.SubElement(rr,Q('object'),id='1',type='model',name='Dorsal fija HS06',pid='100',pindex='0');ob.append(colored_mesh(pr,mask,0,1));b=E.SubElement(r,Q('build'));E.SubElement(b,Q('item'),objectid='1',transform='1 0 0 0 1 0 0 0 1 100 100 0');save(out/'Armadura_dorsal_HS06.3mf',r)
    objs=read_objects(source);report=json.loads((out/'validation.json').read_text());report.update({'hex_projected_clearance_mm':float(Polygon(OUTLINE).distance(MultiPoint(objs[1][0][:,[0,2]]).convex_hull)),'pelvis_vertical_clearance_mm':float(m.bounds[0,2]-objs[9][0][:,2].max()),'bounds_mm':m.bounds.tolist(),'volume_mm3':m.volume,'gold_faces':int(mask.sum()),'preserved_body_and_pelvis':True});(out/'validation.json').write_text(json.dumps(report,indent=2));assert report['hex_projected_clearance_mm']>.2 and report['pelvis_vertical_clearance_mm']>.2
if __name__=='__main__':export(sys.argv[1],sys.argv[2])
