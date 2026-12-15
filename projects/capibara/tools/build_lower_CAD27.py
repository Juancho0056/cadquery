"""CAD27: original lower meshes, localized fit corrections in assembly mm."""
import numpy as np
from cad07_body_reference import npz
BELT_HASH='caebca602420338e059db84f6de57dc700243b0143c74c24f9fa957e8ab67e35'
YELLOW_HASH='d369c47509555c3c0ddef4113306d8365b71cd4c3b5393058ba00b9788f0145c'
YELLOW_R=np.array([[-1.,0,0],[0,5.095003225031222e-08,-.9999999999999989],[0,-.9999999999999993,-5.0950032012927966e-08]])
YELLOW_T=np.array([197.676513671875,41.05842539163348,196.71033885004857])
LIFT=4.5
YELLOW_Z_SCALE=.80
def smooth(x):
    x=np.clip(x,0,1)
    return x*x*(3-2*x)
def belt(v,amount=LIFT):
    a=v.copy();x,y,z=v.T
    w=smooth((z-18)/5)*smooth((y-5)/18)*smooth((np.abs(x)-7)/6)
    dz=amount*w
    r=np.hypot(x,y)
    a[:,:2]+=v[:,:2]/np.maximum(r[:,None],1e-9)*(.45*dz[:,None])
    a[:,2]+=dz
    return a
def yellow(v):
    a=v.copy();base=v[:,2].min()
    a[:,2]=base+YELLOW_Z_SCALE*(v[:,2]-base)
    return a
def originals(master):
    v,f=npz(master/'Correa_ensamblaje.npz',BELT_HASH)
    w,g=npz(master/'R12C20C_Amarilla.npz',YELLOW_HASH)
    return {'belt':(v,f),'yellow':(w@YELLOW_R.T+YELLOW_T,g)}
