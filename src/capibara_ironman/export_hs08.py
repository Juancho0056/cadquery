"""HS08 helmet export: preserves HS07 painted assembly, two-color standalone."""
import sys,json,zipfile,copy,uuid
from pathlib import Path
import numpy as np,trimesh as tm
from lxml import etree as E
from shapely import contains_xy
from shapely.geometry import Polygon
from .measure import Q,CX
from .export import mesh_xml
PN='http://schemas.microsoft.com/3dmanufacturing/production/2015/06';P=lambda n:'{'+PN+'}'+n
IDENT='1 0 0 0 1 0 0 0 1 0 0 0';MATRIX='1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1'
def colors(m,panels):
    c=m.triangles_center;n=m.face_normals;slots=np.zeros(len(c),int)
    slots[(abs(c[:,0]-CX)>21.6)&(n[:,0]*np.sign(c[:,0]-CX)>.6)]=1
    for p in panels:
        a,b,d=p['plane'];y=a*(c[:,0]-CX)+b*(c[:,2]-82)+d
        slots[contains_xy(Polygon(p['footprint']).buffer(.015),c[:,0],c[:,2]) & (c[:,1]>=y-.03)&(c[:,1]<=y+.69)]=1
    return slots
def export(source,out):
    out=Path(out);m=tm.load(out/'helmet.stl');assert m.is_volume and len(m.split())==1
    slots=colors(m,json.loads((out/'panels.json').read_text()));assert 0<slots.sum()<len(slots)
    with zipfile.ZipFile(source) as z:files={n:z.read(n) for n in z.namelist()}
    sub=E.fromstring(files['3D/Objects/object_1.model']);root=E.fromstring(files['3D/3dmodel.model']);settings=E.fromstring(files['Metadata/model_settings.config']);cfg=json.loads(files['Metadata/project_settings.config'])
    sr=sub.find(Q('resources'));bm=sr.find(Q('basematerials'));old=[E.tostring(o) for o in sr.findall(Q('object'))];assert len(old)==11 and len(bm)==7
    comps=root.find(Q('resources')).find(Q('object')).find(Q('components'));so=settings.find('object')
    def meta(parent,k,v):return E.SubElement(parent,'metadata',key=k,value=str(v))
    def append(mesh,oid):
        o=E.SubElement(sr,Q('object'),id=str(oid),type='model',name='Casco Iron Man HS08',pid='100',pindex='0');o.set(P('UUID'),str(uuid.uuid4()));me=mesh_xml(mesh);o.append(me)
        for t,s in zip(me.find(Q('triangles')),slots):
            t.set('paint_color',('4','8')[s]);t.set('pid','100')
            for k in ('p1','p2','p3'):t.set(k,str(s))
        c=E.SubElement(comps,Q('component'),objectid=str(oid),transform=IDENT);c.set(P('path'),'/3D/Objects/object_1.model');c.set(P('UUID'),str(uuid.uuid4()))
        p=E.SubElement(so,'part',id=str(oid),subtype='normal_part');meta(p,'name','Casco Iron Man HS08');meta(p,'matrix',MATRIX);meta(p,'extruder',1);E.SubElement(p,'mesh_stat',face_count=str(len(mesh.faces)),edges_fixed='0',degenerate_facets='0',facets_removed='0',facets_reversed='0',backwards_edges='0')
        for e in so.findall('metadata'):
            if 'face_count' in e.attrib:e.set('face_count',str(sum(len(o.find(Q('mesh')).find(Q('triangles'))) for o in sr.findall(Q('object')))))
    def save(path):
        for name,obj in [('3D/3dmodel.model',root),('3D/Objects/object_1.model',sub),('Metadata/model_settings.config',settings)]:files[name]=E.tostring(obj,encoding='UTF-8',xml_declaration=True)
        files['Metadata/project_settings.config']=json.dumps(cfg,indent=2).encode()
        with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED) as z:
            for name,b in files.items():z.writestr(name,b)
        with zipfile.ZipFile(path) as z:assert z.testzip() is None
    append(m,12);assert old==[E.tostring(o) for o in sr.findall(Q('object'))[:11]]
    save(out/'Capibara_IronMan_HS08_Bambu_color.3mf')
    pr=m.copy();pr.apply_translation(-pr.bounds[0]);pr.export(out/'Casco_HS08.stl')
    sub=E.Element(Q('model'),nsmap=sub.nsmap,unit='millimeter');sr=E.SubElement(sub,Q('resources'));bm=copy.deepcopy(bm);sr.append(bm)
    for i,b in reversed(list(enumerate(bm))):
        if i>1:bm.remove(b)
    for c in list(comps):comps.remove(c)
    for p in so.findall('part'):so.remove(p)
    append(pr,1)
    for k,v in list(cfg.items()):
        if isinstance(v,list) and len(v)==7 and not k.startswith('machine_'):cfg[k]=v[:2]
    cfg['filament_colour']=['#B81E2A','#E8B93E'];cfg['default_filament_colour']=cfg['filament_colour'];cfg['filament_map']=['1']*2;cfg['flush_volumes_matrix']=['0','280','280','0'];cfg['flush_volumes_vector']=['140']*4;cfg['filament_dev_ams_drying_ams_limitations']=['1','0']*2
    if 'filament_self_index' in cfg:cfg['filament_self_index']=['0','1']
    if 'filament_multi_colour' in cfg:cfg['filament_multi_colour']=cfg['filament_colour']
    transform='1 0 0 0 1 0 0 0 1 100 100 0';root.find(Q('build')).find(Q('item')).set('transform',transform);settings.find('assemble').find('assemble_item').set('transform',transform)
    for e in so.findall('metadata'):
        if e.get('key')=='name':e.set('value','Casco HS08 - rojo y dorado')
    save(out/'Casco_HS08_Bambu_color.3mf')
    print('paint',dict(zip(*np.unique(slots,return_counts=True))),flush=True)
if __name__=='__main__':export(sys.argv[1],sys.argv[2])
