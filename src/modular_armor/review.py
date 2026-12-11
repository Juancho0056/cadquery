"""Non-printable 3MF inspection assembly: body and nominal magnets in local frame."""
import argparse,json,zipfile
from pathlib import Path
from lxml import etree as E
import numpy as np
from .audit import read_plate,Q
from .interfaces import InterfaceFrame
NS='http://schemas.microsoft.com/3dmanufacturing/core/2015/02'

def export(source,frames_file,output):
    body=read_plate(source)[1];report=json.loads(Path(frames_file).read_text());frames={k:InterfaceFrame(**v) for k,v in report['frames'].items()}
    root=E.Element(Q('model'),nsmap={None:NS},unit='millimeter');res=E.SubElement(root,Q('resources'));mat=E.SubElement(res,Q('basematerials'),id='100');E.SubElement(mat,Q('base'),name='Body reference',displaycolor='#C9A479FF');E.SubElement(mat,Q('base'),name='Magnet reference',displaycolor='#A2B7C7FF')
    def mesh(oid,name,v,f,color):
        o=E.SubElement(res,Q('object'),id=str(oid),type='model',name=name,pid='100',pindex=str(color));m=E.SubElement(o,Q('mesh'));vv=E.SubElement(m,Q('vertices'));ff=E.SubElement(m,Q('triangles'))
        for p in v:E.SubElement(vv,Q('vertex'),**dict(zip('xyz',map(str,p))))
        for p in f:E.SubElement(ff,Q('triangle'),**dict(zip(('v1','v2','v3'),map(str,p))))
    mesh(1,'Body upper R07 reference',body.vertices,body.faces,0)
    for i,(name,frame) in enumerate(frames.items(),2):
        v,f=frame.disk().tessellate(.025,.1);mesh(i,name,[p.toTuple() for p in v],f,1)
    o=E.SubElement(res,Q('object'),id='99',type='model',name='INSPECTION ONLY - DO NOT PRINT');c=E.SubElement(o,Q('components'))
    for i in range(1,len(frames)+2):E.SubElement(c,Q('component'),objectid=str(i))
    b=E.SubElement(root,Q('build'));E.SubElement(b,Q('item'),objectid='99',transform='1 0 0 0 1 0 0 0 1 85 90 0')
    with zipfile.ZipFile(output,'w',zipfile.ZIP_DEFLATED) as z:
        z.writestr('[Content_Types].xml','<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>')
        z.writestr('_rels/.rels','<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
        z.writestr('3D/3dmodel.model',E.tostring(root,encoding='UTF-8',xml_declaration=True))
    with zipfile.ZipFile(output) as z:
        assert z.testzip() is None
        r=E.fromstring(z.read('3D/3dmodel.model'));m=r.find(Q('resources')).find(Q('object')).find(Q('mesh'));v=np.array([[float(p.get(k)) for k in 'xyz'] for p in m.find(Q('vertices'))]);f=np.array([[int(p.get(k)) for k in ('v1','v2','v3')] for p in m.find(Q('triangles'))]);assert np.array_equal(body.vertices,v) and np.array_equal(body.faces,f)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source');p.add_argument('frames');p.add_argument('output');a=p.parse_args();export(a.source,a.frames,a.output)
