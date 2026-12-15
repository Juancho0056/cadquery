"""Preview compact body with the original body builder, controls and shading.
Run in Blender background, separately from the historical assembly.
blender -b --factory-startup --python-exit-code 1 --python preview_body.py -- MASTER ASSETS OUTPUT.blend
"""
import bpy, hashlib, json, sys
from pathlib import Path
import numpy as np

def run(master,assets,output):
    if output.exists(): raise FileExistsError(output)
    doc=json.loads((assets/'body_manifest.json').read_text(encoding='utf-8'))
    meta=json.loads((master/'Body_validation.json').read_text(encoding='utf-8'))
    expected=json.loads((master/'inventario.json').read_text(encoding='utf-8'))['body_sha256']
    rows={r['name']:r for r in doc['parts']}
    if len(rows)!=13 or set(rows)!={r['name'] for r in meta['parts']}:raise ValueError('Wrong body inventory')
    for r in meta['parts']:
        m=rows[r['name']]
        if m['source_sha256']!=expected[r['name']+'.obj'] or m['origin_mm']!=r['assembly_origin_mm'] or m['vertices']!=r['vertices'] or m['faces']!=r['polygons']:raise ValueError('Body metadata mismatch')
    def read_compact(path):
        row=rows[path.stem]
        if row['asset']!=path.stem+'.npz':raise ValueError('Asset path mismatch')
        asset=assets/row['asset']
        if hashlib.sha256(asset.read_bytes()).hexdigest()!=row['asset_sha256']:raise ValueError('Asset hash mismatch')
        with np.load(asset,allow_pickle=False) as a:
            v,i,o=a['vertices'],a['indices'],a['offsets']
        if v.dtype!=np.float32 or i.dtype!=np.int32 or o.dtype!=np.int32 or v.shape!=(row['vertices'],3) or len(o)!=row['faces']+1 or o[0]!=0 or o[-1]!=len(i) or np.any(np.diff(o)<3) or i.min()<0 or i.max()>=len(v) or not np.isfinite(v).all():raise ValueError('Invalid body NPZ')
        return v.tolist(),[tuple(i[s:e].tolist()) for s,e in zip(o[:-1],o[1:])]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    source=master/'setup_body_master.py'
    ns={'__name__':'compact_body_preview','__file__':str(source)}
    exec(compile(source.read_bytes(),str(source),'exec'),ns)
    original_loader=ns['load_local_module']
    def load(folder,name):
        module=original_loader(folder,name)
        if name=='setup_body':module.read_obj=read_compact
        return module
    ns['load_local_module']=load
    root=ns['run']()
    if len([o for o in root.children if o.type=='MESH'])!=13:raise ValueError('Unexpected body parts')
    upper=next(o for o in root.children if o.name.split('.')[0]=='Body_upper')
    for key in ('neck_height_mm','head_forward_mm'):
        if key not in root or not upper.data.shape_keys or key not in upper.data.shape_keys.key_blocks:raise ValueError('Lost body control')
    root['source_directory']='';root['status']='Compact body preview; equivalence and printing validation pending'
    bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=str(output.resolve()),compress=True)
if __name__=='__main__':
    master,assets,output=map(lambda x:Path(x).resolve(),sys.argv[sys.argv.index('--')+1:])
    run(master,assets,output)
