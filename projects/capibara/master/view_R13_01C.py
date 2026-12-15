from pathlib import Path
D=Path(__file__).resolve().parent
exec((D/'rebuild_R13_01.py').read_text().split('orig=armor')[0])
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import LightSource
fig,axs=plt.subplots(2,3,figsize=(13,7.5),layout='constrained')
for row,ver in enumerate(['B','C']):
 d=np.load(D/f'R13_01{ver}_Pechera.npz');a,b=proj((d['vertices'].astype(float),d['faces']));valid=np.isfinite(a);g=fill(b);gz,gx=np.gradient(g,step);gauge=np.where(valid,(b-a)/np.sqrt(1+gx*gx+gz*gz),np.nan)
 for j,arr in enumerate([a,b]):
  mask=np.isfinite(arr);h=fill(arr); dz,dx=np.gradient(h,step);n=np.stack([dx,-np.ones_like(dx),dz],axis=-1) if j==0 else np.stack([-dx,np.ones_like(dx),-dz],axis=-1);n/=np.linalg.norm(n,axis=-1,keepdims=True);light=np.array([-.35,-.8,.5]) if j==0 else np.array([-.35,.8,.5]);lum=np.clip(n@light,.0,1);rgb=np.ones((*h.shape,3));color=np.array([.81,.61,.25]);rgb[mask]=np.clip((.38+.68*lum[mask,None])*color,0,1);axs[row,j].imshow(rgb,extent=[xs[0]-step/2,xs[-1]+step/2,zs[0]-step/2,zs[-1]+step/2],origin='lower');axs[row,j].set_title(f'R13.01{ver} · '+('Exterior' if j==0 else 'Interior sin booleanas'))
 im=axs[row,2].imshow(gauge,extent=[xs[0],xs[-1],zs[0],zs[-1]],origin='lower',vmin=1.5,vmax=7.5,cmap='viridis');axs[row,2].set_title(f'R13.01{ver} · Espesor estimado (mm)')
 for ax in axs[row]:ax.set(xlim=(-33,33),ylim=(23,62),xlabel='x (mm)',ylabel='z (mm)');ax.set_aspect('equal')
fig.colorbar(im,ax=axs[:,2],shrink=.8);fig.suptitle('Pechera: perímetro y contornos reconstruidos · proyección de las mallas reales',fontsize=15);fig.savefig(D/'R13_01C_Comparacion.png',dpi=180)
