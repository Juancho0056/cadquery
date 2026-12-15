"""R12B, local assembly coordinates in mm. Non-destructive regional design controls.
No claim of mechanical fit or manufacturing readiness. Source R12B required.
"""
from pathlib import Path
import json, zipfile, argparse, hashlib
import numpy as np
from xml.etree import ElementTree as ET

CONTROLS={'neck_height_mm':(-2.,2.), 'head_forward_mm':(-1.5,1.5)}
HEAD={'Muzzle','Nose_mouth','Ear_L','Ear_R','Eye_L','Eye_R'}
NAMES=['Body_upper','Body_lower','Muzzle','Nose_mouth','Ear_L','Ear_R','Foot_L','Foot_R','Hand_L','Hand_R','Eye_L','Eye_R','Waist_key']
NS='http://schemas.microsoft.com/3dmanufacturing/core/2015/02'; Q=lambda k:'{'+NS+'}'+k
MODEL='3D/Objects/object_1.model'

def smooth(x,a,b):
    t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)

def parameters(values=None):
    values={} if values is None else values
    if set(values)-set(CONTROLS):raise ValueError('Unknown parameter')
    out={k:float(values.get(k,0)) for k in CONTROLS}
    if any(not lo<=out[k]<=hi for k,(lo,hi) in CONTROLS.items()):raise ValueError('Parameter outside tested design range')
    return out

def fields(name,v):
    v=np.asarray(v,dtype=float);x,y,z=v.T;zero=np.zeros_like(v)
    out={k:zero.copy() for k in CONTROLS}
    if name in HEAD:
        out['neck_height_mm'][:,2]=1;out['head_forward_mm'][:,1]=-1
    elif name=='Body_upper':
        h=smooth(z,50,60)
        out['neck_height_mm'][:,2]=h;out['head_forward_mm'][:,1]=-h
    elif name not in NAMES:raise ValueError(name)
    return out

def deform(name,v,values=None):
    v=np.asarray(v,dtype=float);p=parameters(values);d=fields(name,v)
    return v+sum((p[k]*d[k] for k in p),np.zeros_like(v))

def read_model(path):
    with zipfile.ZipFile(path) as z:
        root=ET.fromstring(z.read(MODEL))
    objects={}
    for o in root.find(Q('resources')).findall(Q('object')):
        i=int(o.get('id'));m=o.find(Q('mesh'));vs=m.find(Q('vertices'));fs=m.find(Q('triangles'))
        v=np.array([[float(p.get(k)) for k in 'xyz'] for p in vs]);f=np.array([[int(p.get(k)) for k in ('v1','v2','v3')] for p in fs]);objects[i]=(v,f,vs)
    if set(objects)!=set(range(1,14)):raise ValueError('Expected 13 objects')
    return root,objects

def export(source,destination,values):
    p=parameters(values);source=Path(source);destination=Path(destination)
    if source.resolve()==destination.resolve():raise ValueError('Cannot overwrite reference')
    root,objects=read_model(source)
    changed=[];allv=[]
    for i,(v,f,nodes) in objects.items():
        w=deform(NAMES[i-1],v,p);allv.append(w)
        idx=np.flatnonzero(np.any(w!=v,axis=1));changed.append({'part':NAMES[i-1],'moved_vertices':len(idx)})
        for j in idx:
            for k,val in zip('xyz',w[j]):nodes[j].set(k,f'{val:.9f}')
    ET.register_namespace('',NS);ET.register_namespace('p','http://schemas.microsoft.com/3dmanufacturing/production/2015/06');ET.register_namespace('BambuStudio','http://schemas.bambulab.com/package/2021')
    with zipfile.ZipFile(source) as a,zipfile.ZipFile(destination,'w',zipfile.ZIP_DEFLATED) as b:
        for n in a.namelist():
            if n==MODEL and any(q['moved_vertices'] for q in changed): data=ET.tostring(root,encoding='utf-8',xml_declaration=True)
            elif n=='Metadata/model_settings.config':data=a.read(n)
            else:data=a.read(n)
            b.writestr(n,data)
    with zipfile.ZipFile(destination) as z:assert z.testzip() is None
    _,reopened=read_model(destination)
    for i,(v,f,_) in objects.items():
        assert np.array_equal(reopened[i][1],f) and np.allclose(reopened[i][0],deform(NAMES[i-1],v,p),rtol=0,atol=1e-8)
    return {'parameters_mm':p,'parts':changed,'extent_mm':np.ptp(np.vstack(allv),axis=0).tolist(),'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'inspection_only':True,'mechanical_fit':'NOT_RUN','physical':'NOT_RUN'}

if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('source');a.add_argument('destination');a.add_argument('parameters');args=a.parse_args();print(json.dumps(export(args.source,args.destination,json.loads(Path(args.parameters).read_text())),indent=2))
