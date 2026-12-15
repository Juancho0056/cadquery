import json,io,zipfile,numpy as np,trimesh
from scipy.ndimage import map_coordinates, distance_transform_edt
from scipy.sparse import coo_matrix
from pathlib import Path
from numba import njit
P=Path(__file__).parent;z=zipfile.ZipFile('/mnt/data/Capibara_R13_04J_Maestro_Brazos_Magneticos.zip');g=np.load(P/'grid.npz');lo=g['lo'];step=float(g['step']);shape=g['shape'];helmet=g['P01_01'];mask=g['P01_02'];head=np.load(P/'head.npy'); print('head overlap voxels:',[(k,int((g[k]&head).sum())) for k in ['P01_01','P01_02','P01_03','P01_04']],flush=True)
sdf=(distance_transform_edt(~head,sampling=step)-distance_transform_edt(head,sampling=step)).astype(np.float32);sdf-=np.sign(sdf)*step*.5;poses=json.loads(z.read('R12C19J1_Poses.json'))['poses'];p=poses['P01_01'];R=np.array(p['R']);t=np.array(p['t']);d=np.load(io.BytesIO(z.read('R12C19J4_Casco.npz')));v=d['vertices'].astype(float)@R.T+t;f=d['faces'];m=trimesh.Trimesh(v.copy(),f,process=False)
def sample(p):return map_coordinates(sdf,((p-lo)/step).T,order=1,mode='constant',cval=10,prefilter=False)
# Local deformation only: push near-contact vertices along helmet SDF gradient. Smooth displacement with adjacency, then repeat contact projection.
edge=m.edges_unique;A=coo_matrix((np.ones(len(edge)*2),(np.r_[edge[:,0],edge[:,1]],np.r_[edge[:,1],edge[:,0]])),shape=(len(v),len(v))).tocsr();degree=np.asarray(A.sum(axis=1)).ravel();base=v.copy();pre=sample(v);print('vertex distances before',pre.min(),(pre<0).sum(),(pre<.18).sum(),flush=True)
from scipy.spatial import cKDTree
for i in range(12):
 s=sample(v);ids=np.flatnonzero(s<.23);p0=v[ids];grad=np.stack([(sample(p0+np.eye(3)[k]*.25)-sample(p0-np.eye(3)[k]*.25))/.5 for k in range(3)],axis=1);norm=np.linalg.norm(grad,axis=1)
 if not len(ids):break
 delta=grad/np.maximum(norm[:,None],.35)*np.minimum(.25,.25-s[ids])[:,None]
 tree=cKDTree(p0);near=tree.query_ball_point(v,2.2);change=np.zeros_like(v)
 for j,idx in enumerate(near):
  if not idx:continue
  dist=np.linalg.norm(p0[idx]-v[j],axis=1);w=np.exp(-dist**2/(2*.65**2));change[j]=(w[:,None]*delta[idx]).sum(axis=0)/max(w.sum(),1.0)*min(1.,w.max())
 v+=change*.65
post=sample(v);mm=trimesh.Trimesh(v.copy(),f,process=False);print('after',post.min(),(post<0).sum(),'moved',(np.linalg.norm(v-base,axis=1)>.001).sum(),'max',np.linalg.norm(v-base,axis=1).max(),'normal inversions',int(((m.face_normals*mm.face_normals).sum(1)<0).sum()),flush=True)
# independently rasterize mesh on same grid, compare solid overlaps.
src=Path('/mnt/data/r1308a/audit.py').read_text();exec(src[src.index('@njit\ndef rays'):src.index('@njit\ndef compare')]);exec(Path(__file__).with_name('fit.py').read_text().split('@njit\ndef solid')[1].split('occ={}',1)[0].join(['@njit\ndef solid','']))
a,c=rays(mm.triangles,lo,step,*shape[:2]);it,ct,odd=intervals(a,c);new=solid(it,ct,lo[2],step,shape[2]);print('new overlap',int((new&helmet).sum()),'head',int((new&head).sum()),'odd',odd,flush=True)
report={'revision':'R13.08B','grid_mm':step,'original_helmet_head_overlap_voxels':int((helmet&head).sum()),'corrected_helmet_head_overlap_voxels':int((new&head).sum()),'original_helmet_mask_overlap_voxels':int((helmet&mask).sum()),'corrected_helmet_original_mask_overlap_voxels':int((new&mask).sum()),'vertex_distance_to_head_approx_min_before':float(pre.min()),'vertex_distance_to_head_approx_min_after':float(post.min()),'vertices_moved_gt_001':int((np.linalg.norm(v-base,axis=1)>.001).sum()),'max_displacement_mm':float(np.linalg.norm(v-base,axis=1).max()),'face_normal_flips_gt90deg':int(((m.face_normals*mm.face_normals).sum(1)<0).sum()),'watertight':bool(mm.is_watertight),'winding_consistent':bool(mm.is_winding_consistent),'odd_rays':int(odd),'volume_before':float(m.volume),'volume_after':float(mm.volume)}
# verify against corrected mask
md=np.load(P/'mask_world.npz');m2=trimesh.Trimesh(md['vertices'],md['faces'],process=False);a,c=rays(m2.triangles,lo,step,*shape[:2]);it,ct,o2=intervals(a,c);newmask=solid(it,ct,lo[2],step,shape[2]);report['corrected_helmet_corrected_mask_overlap_voxels']=int((new&newmask).sum());report['accepted_candidate']=bool(report['corrected_helmet_head_overlap_voxels']<report['original_helmet_head_overlap_voxels'] and report['corrected_helmet_corrected_mask_overlap_voxels']==0 and report['face_normal_flips_gt90deg']==0 and mm.is_watertight and odd==0 and o2==0)
(P/'R13_08B_Casco_Report.json').write_text(json.dumps(report,indent=2));np.savez_compressed(P/'R13_08B_Casco_candidato.npz',vertices=((v-t)@R).astype(d['vertices'].dtype),faces=f);np.savez_compressed(P/'helmet_world.npz',vertices=v,faces=f);print(report,flush=True)
