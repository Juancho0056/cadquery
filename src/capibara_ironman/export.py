"""Export one dorsal and replace only object 10 in the local V7 assembly."""
import sys, zipfile, re
from pathlib import Path
import trimesh as tm, numpy as np
from lxml import etree as E
from .measure import Q

def mesh_xml(m):
    me=E.Element(Q('mesh'));vs=E.SubElement(me,Q('vertices'));fs=E.SubElement(me,Q('triangles'))
    for x,y,z in m.vertices:E.SubElement(vs,Q('vertex'),x=f'{x:.7f}',y=f'{y:.7f}',z=f'{z:.7f}')
    for a,b,c in m.faces:E.SubElement(fs,Q('triangle'),v1=str(a),v2=str(b),v3=str(c))
    return me

def export(source,stl,out,revision='HS01'):
    if revision not in ('HS01','HS02'):raise ValueError('Unknown dorsal revision')
    m=tm.load(stl);assert m.is_volume and len(m.split())==1
    with zipfile.ZipFile(source) as z: data=z.read('3D/3dmodel.model'); ct=z.read('[Content_Types].xml');rels=z.read('_rels/.rels')
    def save(path,xml):
        with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED) as z:z.writestr('[Content_Types].xml',ct);z.writestr('_rels/.rels',rels);z.writestr('3D/3dmodel.model',xml)
        with zipfile.ZipFile(path) as z:assert z.testzip() is None
    ns='http://schemas.microsoft.com/3dmanufacturing/core/2015/02'; pat=rb'(<object id="10"[^>]*>)<mesh>.*?</mesh>(</object>)'
    me=E.tostring(mesh_xml(m),encoding='UTF-8').replace(b' xmlns:ns0="'+ns.encode()+b'"',b'').replace(b'ns0:',b'')
    updated,n=re.subn(pat,lambda a:a.group(1)+me+a.group(2),data,count=1,flags=re.S);assert n==1
    assert re.sub(pat,b'',updated,flags=re.S)==re.sub(pat,b'',data,flags=re.S)
    save(out/f'Capibara_IronMan_{revision}_montaje.3mf',updated)
    pr=m.copy();pr.apply_transform(tm.transformations.rotation_matrix(-np.pi/2,[1,0,0]));pr.apply_translation(-pr.bounds[0]);pr.export(out/f'Armadura_dorsal_{revision}.stl')
    root=E.Element(Q('model'),nsmap={None:ns},unit='millimeter');r=E.SubElement(root,Q('resources'));mat=E.SubElement(r,Q('basematerials'),id='100');E.SubElement(mat,Q('base'),name=f'Dorsal {revision}',displaycolor='#B81E2AFF');o=E.SubElement(r,Q('object'),id='1',type='model',name=f'Dorsal {revision}',pid='100',pindex='0');o.append(mesh_xml(pr));b=E.SubElement(root,Q('build'));E.SubElement(b,Q('item'),objectid='1',transform='1 0 0 0 1 100 100 0');save(out/f'Armadura_dorsal_{revision}.3mf',E.tostring(root,encoding='UTF-8',xml_declaration=True))
if __name__=='__main__':export(sys.argv[1],sys.argv[2],Path(sys.argv[3]),sys.argv[4] if len(sys.argv)>4 else 'HS01')
