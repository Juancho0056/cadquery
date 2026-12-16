"""Load the actual active parts, not historical assets or both fins and caps."""
from pathlib import Path
import numpy as np
from cad07_body_reference import body,npz
from build_torso_CAD25 import grid,SPACING

def paths(project,m,head_dir=None):
    g=project/'generated';result={}
    def add(n,rev):
        if n in result:raise ValueError('Duplicate active name '+n)
        result[n]=g/rev/(n+'.npz')
    for k,n in m['left_assets'].items():add(n,'CAD13' if k=='glove' else 'CAD12')
    for n in m['right_assets'].values():add(n,'CAD14')
    add(m['chest_asset'],'CAD22');add(m['back_asset'],'CAD25')
    for n in [*m['fin_assets'].values(),*m['cap_assets'].values()]:add(n,'CAD25')
    for n in [m['belt_asset'],m['yellow_asset']]:add(n,'CAD30')
    for n in [*m['boot_assets'].values(),m['platform_asset'],m['cover_asset']]:add(n,'CAD33')
    for k,n in m['head_assets'].items():
        if k=='helmet' and m['revision']=='CAD34':
            result[n]=(head_dir or g/'CAD34')/(n+'.npz')
        else:add(n,'CAD32')
    return result

def load(project,m,head_dir=None):
    p=paths(project,m,head_dir)
    return {n:npz(path,m['assets'][n]['sha256']) for n,path in p.items()}

def pair(a,b):
    v,f=a;w,g=b
    lower=np.maximum(v.min(0),w.min(0));upper=np.minimum(v.max(0),w.max(0))
    if np.any(upper<lower):return {'method':'disjoint bounds','overlap_points':0}
    lo=np.floor((lower-SPACING)/SPACING)*SPACING
    shape=tuple(np.ceil((upper+SPACING-lo)/SPACING).astype(int)+1)
    return {'method':'grid','overlap_points':int((grid(v,f,lo,shape)&grid(w,g,lo,shape)).sum())}

def active(parts,m,mode):
    excluded={m['cover_asset']}
    excluded.update(m['cap_assets' if mode=='fins' else 'fin_assets'].values())
    result={n:p for n,p in parts.items() if n not in excluded}
    v,f=parts[m['cover_asset']]
    for side,pos in m['cover_positions_mm'].items():result['Tapa_'+side+'_CAD33']=(v+np.asarray(pos),f)
    return result
