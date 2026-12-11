"""Export a generic 3MF plate and STEP files, not a slicer profile. Units mm."""
from pathlib import Path
import argparse, json, zipfile
import cadquery as cq
import numpy as np
import trimesh as tm
from lxml import etree as E
from .carriers import fixture_holder, spacer, carrier
NS='http://schemas.microsoft.com/3dmanufacturing/core/2015/02'
Q=lambda x:'{'+NS+'}'+x
THICKNESSES=(.4,1,2,3,4,5,6)

def export(out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    root=E.Element(Q('model'),nsmap={None:NS},unit='millimeter');res=E.SubElement(root,Q('resources'));build=E.SubElement(root,Q('build'))
    h=fixture_holder(); parts=[('Holder_A',h,22,22),('Holder_B',h,56,22)]
    for i,t in enumerate(THICKNESSES):parts.append((f'Spacer_{t:g}_mm',spacer(t),22+26*(i%4),48+26*(i//4)))
    total=0.;report=[];boxes=[]
    for i,(name,s,x,y) in enumerate(parts,1):
        assert s.isValid() and len(s.Solids())==1 and s.Volume()>0
        vertices,faces=s.tessellate(.015,.08);m=tm.Trimesh([v.toTuple() for v in vertices],faces,process=True)
        assert m.is_volume and len(m.split())==1,name
        assert abs(m.volume/s.Volume()-1)<.005
        bbox=m.bounds+np.array([x,y,0]);assert (bbox[0]>=-1e-6).all() and (bbox[1]<=256).all()
        assert all(np.any(bbox[0,:2]>=b[1,:2]+5) or np.any(b[0,:2]>=bbox[1,:2]+5) for b in boxes)
        boxes.append(bbox)
        ob=E.SubElement(res,Q('object'),id=str(i),name=name,type='model');me=E.SubElement(ob,Q('mesh'));vv=E.SubElement(me,Q('vertices'));ff=E.SubElement(me,Q('triangles'))
        for p in m.vertices:E.SubElement(vv,Q('vertex'),**dict(zip('xyz',map(str,p))))
        for f in m.faces:E.SubElement(ff,Q('triangle'),**dict(zip(('v1','v2','v3'),map(str,f))))
        E.SubElement(build,Q('item'),objectid=str(i),transform=f'1 0 0 0 1 0 0 0 1 {x} {y} 0')
        path=out/(name+'.step');cq.exporters.export(s,str(path));r=cq.importers.importStep(str(path)).val();assert r.isValid() and len(r.Solids())==1
        total+=s.Volume();report.append(dict(name=name,dimensions_mm=m.extents.tolist(),volume_mm3=s.Volume(),plate_bounds_mm=bbox.tolist()))
    path=out/'Magnet_gap_test_A1_04.3mf'
    with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED) as z:
        z.writestr('[Content_Types].xml','<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>')
        z.writestr('_rels/.rels','<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
        z.writestr('3D/3dmodel.model',E.tostring(root,encoding='utf-8',xml_declaration=True))
    with zipfile.ZipFile(path) as z:
        assert z.testzip() is None
        r=E.fromstring(z.read('3D/3dmodel.model'));assert len(r.find(Q('build')))==9
        for o in r.find(Q('resources')).findall(Q('object')):
            me=o.find(Q('mesh'));v=[[float(p.get(k)) for k in 'xyz'] for p in me.find(Q('vertices'))];f=[[int(p.get(k)) for k in ('v1','v2','v3')] for p in me.find(Q('triangles'))];assert tm.Trimesh(v,f,process=False).is_volume
    (out/'fixture_report.json').write_text(json.dumps(dict(parts=report,solid_volume_mm3=total,theoretical_solid_mass_g_at_1_27=total*.00127,nominal_gap_mm=[.2]+[t+.2 for t in THICKNESSES],slicer_profile='NOT_INCLUDED',physical='NOT_RUN'),indent=2))
    s=carrier();cq.exporters.export(s,str(out/'Internal_carrier.step'));assert cq.importers.importStep(str(out/'Internal_carrier.step')).val().isValid()
    return path

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('out');a=p.parse_args();print(export(a.out))
