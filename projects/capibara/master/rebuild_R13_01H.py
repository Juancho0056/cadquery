from pathlib import Path
import numpy as np, json, shapely, trimesh
from shapely.geometry import Polygon,LineString
from shapely.geometry.polygon import orient
from shapely.ops import polygonize
from shapely.affinity import scale
D=Path(__file__).resolve().parent
G=json.loads((D/'R13_01G_Parameters.json').read_text()); E=json.loads((D/'R13_01E_Parameters.json').read_text()); poly=Polygon(G['outline']); terms=G['polynomial_terms']; ic=np.array(G['inner_coefficients']);oc=np.array(G['outer_coefficients'])
def design(q):
 x=q[:,0]/34;y=(q[:,1]-42)/18;return np.stack([x**i*y**j for i,j in terms],axis=1)
def point(q,c):
 a=q[:,0]/30;r=design(q)@c;return np.c_[r*np.sin(a),-r*np.cos(a),q[:,1]]
def normals(q,c):
 du=(point(q+[.001,0],c)-point(q-[.001,0],c))/.002;dz=(point(q+[0,.001],c)-point(q-[0,.001],c))/.002;n=np.cross(du,dz);return n/np.linalg.norm(n,axis=1)[:,None]
def surface(q,h):
 rad=np.c_[np.sin(q[:,0]/30),-np.cos(q[:,0]/30),np.zeros(len(q))];return point(q,oc)+rad*(h/(normals(q,oc)*rad).sum(1))[:,None]
# Explicit miter corners. No raster or distance-to-contour relief interpolation.
def inset(a,w):
 e=np.roll(a,-1,axis=0)-a;e/=np.linalg.norm(e,axis=1)[:,None];n=np.c_[-e[:,1],e[:,0]];m=np.roll(n,1,axis=0)+n;return a+w*m/(m*n).sum(1)[:,None]
def quant(a):return np.round(a,5)
# Keep six edges on hex, symmetrical upper panels, and simplify only redundant contour points.
left=orient(Polygon(G['panel_contours'][1]).simplify(.25),sign=1)
polys=[orient(Polygon(G['panel_contours'][0]),sign=1),left,orient(scale(left,xfact=-1,yfact=1,origin=(0,0)),sign=1),orient(Polygon(G['panel_contours'][3]),sign=1),orient(Polygon(G['panel_contours'][4]).simplify(.25),sign=1)]
# All relief footprints must remain inside the G perimeter and not overlap.
lines=[poly.boundary];patches=[];spec=[]
for p,s in zip(polys,E['panels']):
 a=quant(np.array(p.exterior.coords[:-1]));w=s['bevel_parameter_mm'];b=quant(inset(a,w));q=Polygon(a);r=Polygon(b);assert q.is_valid and r.is_valid and q.covers(r) and poly.covers(q),(s['name'],q.is_valid,r.is_valid,poly.covers(q))
 assert all(q.distance(Polygon(t['contour']))>.1 for t in spec)
 h=s['height_mm'];patches.append((r,h,None,None,s['name']+'_top'));lines.extend([q.boundary,r.boundary]);areas=[]
 for i in range(len(a)):
  j=(i+1)%len(a);facet=Polygon([a[i],a[j],b[j],b[i]]);assert facet.is_valid and facet.area>0,(s['name'],i);e=a[j]-a[i];n=np.array([-e[1],e[0]])/np.linalg.norm(e);patches.append((facet,h,a[i],n/w,s['name']+'_bevel_'+str(i)));lines.append(LineString([a[i],b[i]]));areas.append(facet.area)
 assert abs(sum(areas)+r.area-q.area)<1e-7
 spec.append(dict(name=s['name'],contour=a.tolist(),inset=b.tolist(),height_mm=h,bevel_parameter_mm=w,bevel_faces=len(a)))
print('panels',[(x['name'],x['bevel_faces']) for x in spec],flush=True)
x0,z0,x1,z1=poly.bounds;spacing=.7
for x in np.arange(np.floor(x0/spacing)*spacing,x1,spacing):lines.append(LineString([(x,z0-1),(x,z1+1)]))
for z in np.arange(np.floor(z0/spacing)*spacing,z1,spacing):lines.append(LineString([(x0-1,z),(x1+1,z)]))
network=shapely.union_all(lines,grid_size=1e-5);pts=[];heights=[];faces=[];labels=[];lookup={};max_disagreement=0
for cell in polygonize(network):
 rp=cell.representative_point()
 if not poly.covers(rp):continue
 matches=[i for i,(p,*_) in enumerate(patches) if p.covers(rp)]
 assert len(matches)<=1
 idx=matches[0] if matches else -1
 for t in shapely.get_parts(shapely.constrained_delaunay_triangles(cell)):
  xy=quant(np.array(t.exterior.coords)[:3]);cross=np.linalg.det([xy[1]-xy[0],xy[2]-xy[0]])
  if abs(cross)<1e-14:continue
  if idx<0:hh=np.zeros(3)
  else:
   p,h,o,n,_=patches[idx];hh=np.full(3,h) if o is None else h*np.clip((xy-o)@n,0,1)
  ids=[]
  for k,v in zip(xy,hh):
   key=tuple(k)
   if key not in lookup:lookup[key]=len(pts);pts.append(k);heights.append(v)
   else:max_disagreement=max(max_disagreement,abs(heights[lookup[key]]-v))
   ids.append(lookup[key])
  faces.append(ids if cross>0 else ids[::-1]);labels.append(idx)
p=np.array(pts);f=np.array(faces);h=np.array(heights);labels=np.array(labels);N=len(p);print('boundary height consistency',max_disagreement,flush=True);assert max_disagreement<.001
ed=np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]);_,ii,ct=np.unique(np.sort(ed,axis=1),axis=0,return_index=True,return_counts=True);bd=ed[ii[ct==1]];side=np.array([[b,a,a+N] for a,b in bd]+[[b,a+N,b+N] for a,b in bd]);F=np.vstack([f,f[:,::-1]+N,side]);inside=point(p,ic);outside=surface(p,h);V=np.vstack([outside,inside]);m=trimesh.Trimesh(V,F,process=False);print('shell',len(V),len(F),m.is_watertight,m.is_winding_consistent,m.volume,m.area_faces.min(),flush=True);assert m.is_watertight and m.is_winding_consistent and m.volume>0
# Sources use the exact same triangulation and independent closed panel solids for editability.
base=surface(p,np.zeros(N));base_mesh=trimesh.Trimesh(np.vstack([base,inside]),F,process=False);assert base_mesh.is_watertight
np.savez_compressed(D/'R13_01H_Base.npz',vertices=base_mesh.vertices.astype('float32'),faces=F.astype('int32'))
components={}
for t in spec:
 name=t['name'];mask=np.array([i>=0 and patches[i][4].startswith(name+'_') for i in labels]);ff=f[mask];used,inv=np.unique(ff,return_inverse=True);ff=inv.reshape(-1,3);nn=len(used);ee=np.vstack([ff[:,[0,1]],ff[:,[1,2]],ff[:,[2,0]]]);_,ii,ct=np.unique(np.sort(ee,axis=1),axis=0,return_index=True,return_counts=True);bde=ee[ii[ct==1]];vv=np.vstack([outside[used],surface(p[used],np.full(nn,-.3))]);fff=np.vstack([ff,ff[:,::-1]+nn,[[b,a,a+nn] for a,b in bde],[[b,a+nn,b+nn] for a,b in bde]]);mm=trimesh.Trimesh(vv,fff,process=False);assert mm.is_watertight and mm.is_winding_consistent;components[name+'_v']=vv.astype('float32');components[name+'_f']=fff.astype('int32')
np.savez_compressed(D/'R13_01H_Relieves.npz',**components)
np.savez_compressed(D/'R13_01H_Carcasa.npz',vertices=V.astype('float32'),faces=F.astype('int32'),parameter=p,relief=h,patch_labels=labels,base_thickness=np.linalg.norm(base-inside,axis=1))
# Store explicit analytic patch definitions and diagnostics.
(D/'R13_01H_Parameters.json').write_text(json.dumps(dict(G,panels=spec,method='explicit polygonal miter facets, constrained triangulation with shared vertices; independent editable solids',max_shared_height_disagreement_mm=max_disagreement,grid_mm=spacing),indent=2))
m.export(D/'H_shell.stl')
