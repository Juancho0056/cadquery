"""Original body/armor reference loader. Geometry remains in assembly millimetres."""
from pathlib import Path
import hashlib, io, json
import numpy as np

BODY_META='a42f6afcf7c5e7f1048b5494040bd5e611a2c742a9ff4261526454ffa9d56700'
BODY_HASHES={
'Body_upper':'f132b96e9942e862715988bf0c16684c44310d84ac9ecedb40f0cbb25b9d592a',
'Body_lower':'62c7501f29694bc8637b755aac91c53653489dbb995e4785fa485b2da121055b',
'Muzzle':'dc66da265fdf42586b88bd6713d0240feed8da23f7908e03e201c1a2cb6ab994',
'Nose_mouth':'33808f6323e1eadaf307570826eef17c2d06cb4ed0c94e7ad4bc33a48c406220',
'Ear_L':'acf5efeb1fe133d60821e95a248543a4366d9c3b6cd887b4bf5481f876555be4',
'Ear_R':'a8429a4bfbacf8e94ee35dd85ed0bf3e4d7ed5aff5cade9ac999e3b4cba40eba',
'Foot_L':'4f9219eb53b3afb1a3d50d98cf640a1b8e08c7a74710573ba42b0b3713530381',
'Foot_R':'d7b2abb7f5a9018bacd2fc5241b8aef911bb8860c2b7266fcfc60b74b2ee5320',
'Hand_L':'bb2a843f305fdde3c8034c5ac83ea59d3d0df200a98c58f00ccb1963b8380d6d',
'Hand_R':'aac247949d48afb6bfc3922e498ed22c7a9650e826d795d9868de810515970ee',
'Eye_L':'f55071b27061bf5aa1c84e9fbc105aaf158ee2d643410bc8a4f8ef856305bf02',
'Eye_R':'28d7212cb6fb175c8ba2f4b44f30edc959671c23581e8fbe8b0439016f9716e3',
'Waist_key':'654a306ac90851e9bf2b56136aeee302fd92c766a874be53e6e424dc423f0640'}
ARMOR={
'Original_Muneca':('R13_04R_Antebrazo_L.npz','a843b4bfac3bbfacc8c0b0cfb9a21494ba19e0fb1a4356eb0b90aefb14de38e0'),
'Original_Union':('R13_04M_Union_L.npz','48599ff0bfced3b9cb2266daf1a726a96f2770c71b0ac8814d05daeca890331d'),
'Original_Hombrera':('R13_04R_Hombrera_L.npz','4c363ae1f233d246e61b4dff21b1836465a6113194a3de4465c4e3a0865229c5'),
'Original_Guante':('R13_04M_Mano_L.npz','a8a10c47be1acea28ccb8016580d426d45b9111a2c4fba2cf4a09e333526c393')}
def checked(path,sha):
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=sha:raise ValueError('Archivo original incorrecto o no hidratado: '+str(path)+'; ejecutar git lfs pull')
    return raw
def npz(path,sha):
    with np.load(io.BytesIO(checked(path,sha)),allow_pickle=False) as a:v,f=a['vertices'],a['faces']
    if v.ndim!=2 or v.shape[1]!=3 or f.ndim!=2 or f.shape[1]!=3 or not np.isfinite(v).all() or f.min()<0 or f.max()>=len(v):raise ValueError('Invalid NPZ: '+str(path))
    return v,f
def body(master):
    meta=json.loads(checked(master/'Body_validation.json',BODY_META))
    result={}
    for row in meta['parts']:
        name=row['name'];v=[];f=[]
        for line in checked(master/(name+'.obj'),BODY_HASHES[name]).decode('utf-8').splitlines():
            a=line.split()
            if a and a[0]=='v':v.append(list(map(float,a[1:4])))
            elif a and a[0]=='f':
                ids=[int(x.split('/')[0])-1 for x in a[1:]]
                f.extend([[ids[0],ids[i],ids[i+1]] for i in range(1,len(ids)-1)])
        if len(v)!=row['vertices'] or len(f)!=row['triangles']:raise ValueError('Body inventory mismatch: '+name)
        result[name]=(np.asarray(v)+row['assembly_origin_mm'],np.asarray(f,dtype=np.int64))
    if set(result)!=set(BODY_HASHES):raise ValueError('Incomplete body')
    return result
def armor(master):
    return {name:npz(master/path,sha) for name,(path,sha) in ARMOR.items()}
