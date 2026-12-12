"""R12A regional body controls, mm; reference assembly coordinates, front -Y.
No manufacturing or complete fit claim. Caller supplies a verified source mesh.
"""
import numpy as np

CONTROLS={'neck_height_mm':(-2.,2.), 'head_forward_mm':(-1.5,1.5)}
HEAD={'Muzzle','Nose_mouth','Ear_L','Ear_R','Eye_L','Eye_R'}
NAMES=['Body_upper','Body_lower','Muzzle','Nose_mouth','Ear_L','Ear_R','Foot_L','Foot_R','Hand_L','Hand_R','Eye_L','Eye_R']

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
