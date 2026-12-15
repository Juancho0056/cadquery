import numpy as np
from scipy.optimize import minimize,LinearConstraint
A=np.load('R13_01D_Carcasa.npz'); E=np.load('R13_01E_Base.npz');P=A['parameter'];N=len(P);base=E['vertices'][:N].astype(float);inner=E['vertices'][N:].astype(float);norm=A['normal'];r0=np.linalg.norm(base[:,:2],axis=1);phi=np.arctan2(base[:,0],-base[:,1]);z=base[:,2];rad=np.c_[np.sin(phi),-np.cos(phi),np.zeros(N)];dn=(norm*rad).sum(1);th=((base-inner)*norm).sum(1)
from shapely.geometry import Polygon
import json,shapely
outline=Polygon(json.load(open('R13_01D_Parameters.json'))['outline']);dist=shapely.distance(shapely.points(P),outline.boundary)
# keep outer reinforcement at both magnetic footprints, minimum local normal thickness throughout
rim=dist<.001;protect=(abs(base[:,0])<16)&(z>42)&(z<51)
limit=r0+(np.where(rim,2.40,1.95)-th)/dn
limit[protect]=np.maximum(limit[protect],r0[protect]-.12)
# polynomial in actual angle and height, reflection symmetric
x=phi/1.15;y=(z-42)/17
for k in [3,4,5,6]:
 terms=[(i,j) for i in range(0,7,2) for j in range(k+1) if i+j<=k+2];X=np.array([x**i*y**j for i,j in terms]).T
 c=np.linalg.lstsq(X,r0,rcond=None)[0]; fun=lambda c: np.mean((X@c-r0)**2); jac=lambda c: 2*X.T@(X@c-r0)/N
 fit=minimize(fun,c,jac=jac,constraints=[LinearConstraint(X,limit,np.inf)],method='SLSQP',options={'maxiter':100,'ftol':1e-10}); delta=X@fit.x-r0
 print(k,fit.success,fit.fun,np.round(np.percentile(delta,[0,1,25,50,75,99,100]),3), 'violation', (X@fit.x-limit).min(), 'coeff',len(terms),flush=True)
 if k==4: np.savez('fitF.npz',r=X@fit.x,coeff=fit.x,terms=terms,delta=delta)
