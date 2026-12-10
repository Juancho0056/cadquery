"""Extend the approved native Bambu color assembly, preserving existing painted faces."""
import sys,json,zipfile,uuid,copy
from pathlib import Path
import numpy as np,trimesh as tm
from lxml import etree as E
from shapely import contains_xy
from shapely.geometry import Polygon
from .measure import Q,CX
from .export import mesh_xml
PN='http://schemas.microsoft.com/3dmanufacturing/production/2015/06';P=lambda n:'{'+PN+'}'+n
IDENT='1 0 0 0 1 0 0 0 1 0 0 0';MATRIX='1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1'
PAL=['#B81E2A','#E8B93E','#C9A479','#66442E','#231F20','#38B9F0','#E5F9FF'];CODES=['4','8','0C','1C','2C','3C','4C']
def mask_colors(m,panels):
    c=m.triangles_center.copy();c[:,1]*=-1;slots=np.zeros(len(c),int)
    for p in panels:
        if not p['slot']:continue
        a,b,d=p['plane'];y=a*(c[:,0]-CX)+b*(c[:,2]-40)+d
        sel=contains_xy(Polygon(p['footprint']).buffer(.012),c[:,0],c[:,2]) & (c[:,1]>=y-.66) & (c[:,1]<=y+.035)
        slots[sel]=p['slot']
    return slots
def export(source,out):
    out=Path(out);m=tm.load(out/'front_local.stl');m.apply_transform(np.diag([1,-1,1,1]));m.export(out/'pechera.stl')
    slots=mask_colors(m,json.loads((out/'panels.json').read_text()));assert all((slots==i).any() for i in (0,1,5,6))
    np.save(out/'color_slots.npy',slots)
    with zipfile.ZipFile(source) as z:files={n:z.read(n) for n in z.namelist()}
    sub=E.fromstring(files['3D/Objects/object_1.model']);root=E.fromstring(files['3D/3dmodel.model']);settings=E.fromstring(files['Metadata/model_settings.config']);cfg=json.loads(files['Metadata/project_settings.config'])
    sr=sub.find(Q('resources'));bm=sr.find(Q('basematerials'));assert len(bm)==5
    old=[E.tostring(o) for o in sr.findall(Q('object'))]
    for name,col in [('Azul reactor',PAL[5]),('Blanco reactor',PAL[6])]:E.SubElement(bm,Q('base'),name=name,displaycolor=col+'FF')
    def colored(mesh,sl,oid):
        o=E.Element(Q('object'),id=str(oid),type='model',name='Pechera Iron Man HS07',pid='100',pindex='0');o.set(P('UUID'),str(uuid.uuid4()));me=mesh_xml(mesh);o.append(me)
        for t,s in zip(me.find(Q('triangles')),sl):
            t.set('paint_color',CODES[s]);t.set('pid','100')
            for key in ('p1','p2','p3'):t.set(key,str(s))
        return o
    def meta(parent,k,v):return E.SubElement(parent,'metadata',key=k,value=str(v))
    def part(so,oid,count):
        p=E.SubElement(so,'part',id=str(oid),subtype='normal_part');meta(p,'name','Pechera Iron Man HS07');meta(p,'matrix',MATRIX);meta(p,'extruder',1);E.SubElement(p,'mesh_stat',face_count=str(count),edges_fixed='0',degenerate_facets='0',facets_removed='0',facets_reversed='0',backwards_edges='0')
    def comp(comps,oid):
        c=E.SubElement(comps,Q('component'),objectid=str(oid),transform=IDENT);c.set(P('path'),'/3D/Objects/object_1.model');c.set(P('UUID'),str(uuid.uuid4()))
    comps=root.find(Q('resources')).find(Q('object')).find(Q('components'));so=settings.find('object');sr.append(colored(m,slots,11));comp(comps,11);part(so,11,len(m.faces))
    assert old==[E.tostring(o) for o in sr.findall(Q('object'))[:10]]
    def set_count(so,n):
        for e in so.findall('metadata'):
            if 'face_count' in e.attrib:e.set('face_count',str(n))
    set_count(so,sum(len(o.find(Q('mesh')).find(Q('triangles'))) for o in sr.findall(Q('object'))))
    for k,v in list(cfg.items()):
        if isinstance(v,list) and len(v)==5 and not k.startswith('machine_'):cfg[k]=v+[copy.deepcopy(v[0]),copy.deepcopy(v[0])]
    cfg['filament_colour']=PAL;cfg['default_filament_colour']=PAL;cfg['filament_map']=['1']*7;cfg['flush_volumes_matrix']=['0' if i==j else '280' for i in range(7) for j in range(7)];cfg['flush_volumes_vector']=['140']*14;cfg['filament_dev_ams_drying_ams_limitations']=['1','0']*7
    if 'filament_multi_colour' in cfg:cfg['filament_multi_colour']=PAL
    if 'filament_self_index' in cfg:cfg['filament_self_index']=[str(i) for i in range(7)]
    def save(path):
        for name,obj in [('3D/3dmodel.model',root),('3D/Objects/object_1.model',sub),('Metadata/model_settings.config',settings)]:files[name]=E.tostring(obj,encoding='UTF-8',xml_declaration=True)
        files['Metadata/project_settings.config']=json.dumps(cfg,indent=2).encode()
        with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED) as z:
            for name,b in files.items():z.writestr(name,b)
        with zipfile.ZipFile(path) as z:assert z.testzip() is None
    save(out/'Capibara_IronMan_HS07_Bambu_color.3mf')
    pr=m.copy();pr.apply_transform(tm.transformations.rotation_matrix(-np.pi/2,[1,0,0]));pr.apply_translation(-pr.bounds[0]);pr.export(out/'Pechera_HS07.stl')
    sub=E.Element(Q('model'),nsmap=sub.nsmap,unit='millimeter');sr=E.SubElement(sub,Q('resources'));bm=copy.deepcopy(bm);sr.append(bm)
    for c in list(comps):comps.remove(c)
    for p in so.findall('part'):so.remove(p)
    idx=[0,1,5,6];local=np.zeros(len(slots),int)
    for i,s in enumerate(idx):local[slots==s]=i
    ob=colored(pr,slots,1)
    for t,s in zip(ob.find(Q('mesh')).find(Q('triangles')),local):
        t.set('paint_color',CODES[s])
        for k in ('p1','p2','p3'):t.set(k,str(s))
    sr.append(ob);comp(comps,1);part(so,1,len(pr.faces));set_count(so,len(pr.faces))
    for i,base in reversed(list(enumerate(bm))):
        if i not in idx:bm.remove(base)
    for k,v in list(cfg.items()):
        if isinstance(v,list) and len(v)==7 and not k.startswith('machine_'):cfg[k]=[v[i] for i in idx]
    cfg['filament_colour']=[PAL[i] for i in idx];cfg['default_filament_colour']=cfg['filament_colour'];cfg['filament_map']=['1']*4;cfg['flush_volumes_matrix']=['0' if i==j else '280' for i in range(4) for j in range(4)];cfg['flush_volumes_vector']=['140']*8;cfg['filament_dev_ams_drying_ams_limitations']=['1','0']*4
    if 'filament_self_index' in cfg:cfg['filament_self_index']=[str(i) for i in range(4)]
    if 'filament_multi_colour' in cfg:cfg['filament_multi_colour']=cfg['filament_colour']
    transform='1 0 0 0 1 0 0 0 1 100 100 0';root.find(Q('build')).find(Q('item')).set('transform',transform);settings.find('assemble').find('assemble_item').set('transform',transform)
    for e in so.findall('metadata'):
        if e.get('key')=='name':e.set('value','Pechera HS07 - cuatro colores')
    save(out/'Pechera_HS07_Bambu_color.3mf');print('COLOR COUNTS',dict(zip(*np.unique(slots,return_counts=True))),flush=True)
if __name__=='__main__':export(sys.argv[1],sys.argv[2])
