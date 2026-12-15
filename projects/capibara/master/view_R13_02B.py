from pathlib import Path
D=Path(__file__).resolve().parent
exec((D/'view_R13_01H.py').read_text().split('fig,axs=')[0])
A=get('R13_02A_Pechera.npz');B=get('R13_02B_Pechera.npz');fig,axs=plt.subplots(2,3,figsize=(13,8),layout='constrained');
for i,(M,label) in enumerate([(A,'R13.02A'),(B,'R13.02B')]):
 for j,(d,title) in enumerate([((0,-1,0),'Frente'),((1,-.7,.2),'Lateral'),((0,1,.1),'Interior')]):render(axs[i,j],M,d,label+' · '+title)
fig.suptitle('Mallas reales · mismo contorno y placas originales · iluminación por cara');fig.savefig(D/'R13_02B_Comparacion.png',dpi=145);plt.close(fig)
# Actual raster difference; dimensions in mm, no deceptive visual smoothing.
x=np.arange(-10,10,.075);z=np.arange(37,55,.075);a,_=raster(*A,x[0],z[0],.075,len(x),len(z));b,_=raster(*B,x[0],z[0],.075,len(x),len(z));d=np.full(a.shape,np.nan);ok=np.isfinite(a)&np.isfinite(b);d[ok]=b[ok]-a[ok];fig,ax=plt.subplots(figsize=(7,6),layout='constrained');im=ax.imshow(d,origin='lower',extent=[x[0],x[-1],z[0],z[-1]],vmin=-.04,vmax=.04,cmap='coolwarm');fig.colorbar(im,ax=ax,label='Cambio en profundidad Y (mm)');ax.set_title('Ajuste localizado de la superficie del hexágono');ax.set_xlabel('X (mm)');ax.set_ylabel('Z (mm)');fig.savefig(D/'R13_02B_Hexagono.png',dpi=150)
