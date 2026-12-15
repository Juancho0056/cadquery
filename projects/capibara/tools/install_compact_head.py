"""Apply compact R13.08B keys to the already built J4/J3 objects. Blender only."""
import hashlib,json
from pathlib import Path
import numpy as np

def sha(data):return hashlib.sha256(data).hexdigest()
def install(objects,folder):
    folder=Path(folder)
    rows=json.loads((folder/'head_manifest.json').read_text(encoding='utf-8'))['parts']
    expected={'P01_01':('R12C19J4_Ajuste_lengueta_y_borde','R13_08B_Ajuste_cabeza'),'P01_02':('R12C19J3_Ajuste_borde_mascara','R13_08B_Ajuste_casco')}
    if len(rows)!=2 or {r['id'] for r in rows}!=set(expected):raise ValueError('Wrong head manifest')
    prepared=[]
    for r in rows:
        if (r['prior_key'],r['new_key'])!=expected[r['id']]:raise ValueError('Unexpected key names')
        candidates=[o for o in objects if o.type=='MESH' and o.get('id_original')==r['id'] and o.data.shape_keys and r['prior_key'] in o.data.shape_keys.key_blocks]
        if len(candidates)!=1:raise ValueError('Ambiguous head object: '+r['id'])
        ob=candidates[0];keys=ob.data.shape_keys.key_blocks
        if r['new_key'] in keys or not ob.data.shape_keys.use_relative or len(ob.data.vertices)!=r['vertices'] or len(ob.data.polygons)!=r['faces']:raise ValueError('Unexpected key state or topology')
        if not np.array_equal(np.asarray(ob['source_center_mm']),r['center_mm']):raise ValueError('Unexpected original center')
        prior=keys[r['prior_key']];coords=np.empty((r['vertices'],3),dtype='<f4')
        prior.data.foreach_get('co',coords.ravel())
        if sha(coords.tobytes())!=r['prior_local_sha256']:raise ValueError('Prior key hash mismatch')
        if r['asset']!=r['id']+'_R13_08B_key.npz':raise ValueError('Wrong asset name')
        asset=folder/r['asset']
        if sha(asset.read_bytes())!=r['asset_sha256']:raise ValueError('Asset hash mismatch')
        with np.load(asset,allow_pickle=False) as d:i,v=d['indices'],d['coordinates']
        if i.dtype!=np.int32 or v.dtype!=np.float32 or i.shape!=(r['changed_vertices'],) or v.shape!=(len(i),3) or np.any(np.diff(i)<=0) or np.any(i<0) or np.any(i>=len(coords)) or not np.isfinite(v).all():raise ValueError('Invalid sparse key')
        coords[i]=v
        if sha(coords.tobytes())!=r['target_local_sha256']:raise ValueError('Reconstructed key hash mismatch')
        prepared.append((ob,prior,r,coords))
    # All data validated before modifying either object.
    for ob,prior,r,coords in prepared:
        key=ob.shape_key_add(name=r['new_key'],from_mix=False);key.relative_key=prior
        key.data.foreach_set('co',coords.ravel());key.value=1.0;ob.data.update()
        ob['status']='R13.08B compact reversible adjustment; magnets pending; not approved for printing'
    return [x[0] for x in prepared]
