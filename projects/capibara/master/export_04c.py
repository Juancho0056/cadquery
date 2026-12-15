import zipfile,json,hashlib,numpy as np,trimesh
from pathlib import Path
from lxml import etree
from scipy.spatial.transform import Rotation
D=Path(__file__).resolve().parent
out=Path('/mnt/data');ns='http://schemas.microsoft.com/3dmanufacturing/core/2015/02';tag=lambda x:'{'+ns+'}'+x
old=out/'Capibara_R13_04B_Brazos_revision.3mf';z=zipfile.ZipFile(old);root=etree.fromstring(z.read('3D/3dmodel.model'));objs=root.find(tag('resources')).findall(tag('object'));rows=json.loads((D/'R13_04C_Report.json').read_text());meshes=[]
for i,side in enumerate(['L','R']):
 orig=np.load(D/f'Brazal_{side}_ensamblaje.npz')['vertices'].astype(float); oldv=np.array([[float(t.get(k)) for k in ('x','y','z')] for t in objs[i].find(tag('mesh')).find(tag('vertices'))]);assert orig.shape==oldv.shape
 a=orig[::11];b=oldv[::11];u,s,vt=np.linalg.svd((a-a.mean(0)).T@(b-b.mean(0)));rot=u@vt;err=np.max(np.linalg.norm((a-a.mean(0))@rot-(b-b.mean(0)),axis=1));print('old orientation',side,err,rot,flush=True);assert err<.01
 d=np.load(D/f'Brazo_Completo_{side}_R13_04C.npz');v=d['vertices'];f=d['faces'];m=trimesh.Trimesh(v,f,process=False);n=np.array(next(s['normal'] for s in json.loads((D/'R12C21A_Report.json').read_text())['arm_proposed_seats'] if s['name']=='arm_'+side));
 # compare candidates within 30 deg of previously selected orientation, with mouth facing up; score severe overhang and base proximity.
 candidates=[]
 for ax in ['x','y']:
  for angle in range(-30,31,10):
   R=rot@Rotation.from_euler(ax,angle,degrees=True).as_matrix().T;vn=v@R;nn=m.face_normals@R;zmin=vn[:,2].min();zc=vn[f].mean(1)[:,2];area=m.area_faces;over=(nn[:,2]<-.7071)&(zc>zmin+.32);moderate=(nn[:,2]<-.5)&(zc>zmin+.32);near=(zc<zmin+.35);mouth=(-n@R)[2]
   if mouth<.60:continue
   score=area[over].sum()+.25*area[moderate].sum()-min(area[near].sum(),30)*.5;candidates.append((score,ax,angle,R,area[over].sum(),area[near].sum(),mouth))
 if not candidates:raise RuntimeError('No viable orientation')
 score,ax,angle,R,over,near,mouth=min(candidates,key=lambda a:a[0]);p=v@R;p[:,:2]-=(p[:,:2].min(0)+p[:,:2].max(0))/2;p[:,:2]+=[100 if side=='L' else 156,128];p[:,2]-=p[:,2].min();nn=m.face_normals@R;zc=p[f].mean(1)[:,2];# force supports on steep underside above bed; exclude nominal bore vicinity to avoid internal support.
 c=np.array(next(s['center'] for s in json.loads((D/'R12C21A_Report.json').read_text())['arm_proposed_seats'] if s['name']=='arm_'+side));q=v[f].mean(1)-c;axial=q@n;rad=np.linalg.norm(q-axial[:,None]*n,axis=1);bore=(rad<3.7)&(axial<5.4)&(axial>0.5);paint=(nn[:,2]<-.65)&(zc>.45)&~bore
 rows[i]['print']={'rotation_adjust_axis':ax,'rotation_adjust_deg':angle,'severe_overhang_area_mm2':float(over),'near_bed_face_area_mm2':float(near),'mouth_up_cosine':float(mouth),'painted_faces':int(paint.sum()),'bounds_mm':[p.min(0).tolist(),p.max(0).tolist()]};print(side,rows[i]['print'],flush=True);meshes.append((side,p,f,paint))
path=out/'Capibara_R13_04C_Brazos_Completos_REVISION.3mf'
with zipfile.ZipFile(path,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=5) as w:
 for name in ['[Content_Types].xml','_rels/.rels']:w.writestr(name,z.read(name))
 with w.open('3D/3dmodel.model','w') as o:
  o.write(f'<?xml version="1.0" encoding="UTF-8"?><model unit="millimeter" xmlns="{ns}" xmlns:slic3rpe="http://schemas.slic3r.org/3mf/2017/06"><resources>'.encode())
  for i,(side,v,f,paint) in enumerate(meshes,1):
   o.write(f'<object id="{i}" name="Brazo_completo_R13_04C_{side}" type="model"><mesh><vertices>'.encode());o.write(''.join(f'<vertex x="{x:.7f}" y="{y:.7f}" z="{zz:.7f}"/>' for x,y,zz in v).encode());o.write(b'</vertices><triangles>');o.write(''.join(f'<triangle v1="{a}" v2="{b}" v3="{c}"'+(' paint_supports="4" slic3rpe:custom_supports="4"' if mark else '')+'/>' for (a,b,c),mark in zip(f,paint)).encode());o.write(b'</triangles></mesh></object>')
  o.write(b'</resources><build><item objectid="1"/><item objectid="2"/></build></model>')
with zipfile.ZipFile(path) as w:
 assert w.testzip() is None;r=etree.fromstring(w.read('3D/3dmodel.model'));assert len(r.find(tag('resources')))==2
(D/'R13_04C_Report.json').write_text(json.dumps(rows,indent=2));print(path,flush=True)
