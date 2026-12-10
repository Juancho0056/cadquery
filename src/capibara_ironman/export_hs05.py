"""Export HS05 as an assembly and a separated, proposed print layout."""
import sys,json,zipfile
from pathlib import Path
import numpy as np
import trimesh as tm
from lxml import etree as E
from .measure import Q
from .export import mesh_xml
NAMES=['main_L','side_L','main_R','side_R']

def export(source,out):
    out=Path(out); hs={h['name']:h for h in json.loads((out/'hinges.json').read_text())}
    names=['base']+NAMES+[n+'_'+k for n in NAMES for k in ('pin','cap')]
    meshes={n:tm.load(out/(n+'.stl')) for n in names}
    assert all(m.is_volume and len(m.split())==1 for m in meshes.values())
    with zipfile.ZipFile(source) as z: root=E.fromstring(z.read('3D/3dmodel.model'));ct=z.read('[Content_Types].xml');rels=z.read('_rels/.rels')
    def save(path,r):
        with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED) as z:
            z.writestr('[Content_Types].xml',ct);z.writestr('_rels/.rels',rels);z.writestr('3D/3dmodel.model',E.tostring(r,encoding='UTF-8',xml_declaration=True))
        with zipfile.ZipFile(path) as z:assert z.testzip() is None
    res=root.find(Q('resources'));materials=res.find(Q('basematerials'));base_id=len(materials); E.SubElement(materials,Q('base'),name='Rojo',displaycolor='#B81E2AFF');E.SubElement(materials,Q('base'),name='Dorado',displaycolor='#E8B93EFF');E.SubElement(materials,Q('base'),name='Pasadores',displaycolor='#666A73FF')
    color=lambda n: base_id if n=='base' else base_id+1 if n in NAMES else base_id+2
    preserved=[E.tostring(res.find(f"{Q('object')}[@id='{i}']")) for i in range(1,10)]
    obj=res.find(f"{Q('object')}[@id='10']");obj.remove(obj.find(Q('mesh')));obj.set('pindex',str(base_id));obj.set('name','Dorsal fija HS05');obj.append(mesh_xml(meshes['base']))
    group=res.find(f"{Q('object')}[@id='99']");components=group.find(Q('components'))
    for i,n in enumerate(names[1:],11):
        o=E.Element(Q('object'),id=str(i),type='model',name=n,pid='100',pindex=str(color(n)));o.append(mesh_xml(meshes[n]));res.insert(res.index(group),o);E.SubElement(components,Q('component'),objectid=str(i))
    assert preserved==[E.tostring(res.find(f"{Q('object')}[@id='{i}']")) for i in range(1,10)]
    save(out/'Capibara_IronMan_HS05_cerrado.3mf',root)
    for i,n in enumerate(names[1:],11):
        if n in NAMES:
            o=res.find(f"{Q('object')}[@id='{i}']");o.remove(o.find(Q('mesh')));o.append(mesh_xml(tm.load(out/(n+'_open.stl'))))
    save(out/'Capibara_IronMan_HS05_abierto.3mf',root)
    ns='http://schemas.microsoft.com/3dmanufacturing/core/2015/02';r=E.Element(Q('model'),nsmap={None:ns},unit='millimeter');rr=E.SubElement(r,Q('resources'));mat=E.SubElement(rr,Q('basematerials'),id='100')
    for name,col in [('Rojo','#B81E2AFF'),('Dorado','#E8B93EFF'),('Pasadores','#666A73FF')]:E.SubElement(mat,Q('base'),name=name,displaycolor=col)
    build=E.SubElement(r,Q('build'));x,y,rowheight=8.,8.,0.
    for i,n in enumerate(names,1):
        m=meshes[n].copy()
        if n=='base':m.apply_transform(tm.transformations.rotation_matrix(-np.pi/2,[1,0,0]))
        else:
            h=hs[n.split('_pin')[0].split('_cap')[0]];u,v,no=map(np.array,(h['u'],h['v'],h['n']))
            axes=np.array([u,v,no]) if not n.endswith('_cap') else np.array([v,no,u])
            T=np.eye(4);T[:3,:3]=axes;m.apply_transform(T)
        m.apply_translation(-m.bounds[0]);w,d,_=m.extents
        if x+w>245:x=8.;y+=rowheight+8;rowheight=0.
        assert y+d<245
        m.export(out/(n+'_print.stl'));o=E.SubElement(rr,Q('object'),id=str(i),type='model',name=n,pid='100',pindex=str(color(n)-base_id));o.append(mesh_xml(m));E.SubElement(build,Q('item'),objectid=str(i),transform=f'1 0 0 0 1 0 0 0 1 {x:.6f} {y:.6f} 0');x+=w+8;rowheight=max(rowheight,d)
    save(out/'Armadura_dorsal_HS05_placa.3mf',r)
if __name__=='__main__':export(sys.argv[1],sys.argv[2])
