from pathlib import Path
D=Path(__file__).resolve().parent
exec((D/'view_R13_01H.py').read_text().split('fig,axs=')[0])
fig,axs=plt.subplots(1,2,figsize=(10,5),layout='constrained')
view=np.array([.75,-1,.14]);view/=np.linalg.norm(view);u=np.cross([0,0,1],view);u/=np.linalg.norm(u);w=np.cross(view,u)
for ax,rev in zip(axs,['G','H']):
 m=get('R13_01'+rev+'_Pechera.npz');render(ax,m,view,'R13.01'+rev+' · Hexágono central');v=m[0];sel=(abs(30*np.arctan2(v[:,0],-v[:,1]))<8)&(v[:,2]>39.6)&(v[:,2]<52.4);q=v[sel];cx=q@u;cy=q@w;ax.set_xlim(cx.min()-1.3,cx.max()+1.3);ax.set_ylim(cy.min()-1.1,cy.max()+1.1)
fig.suptitle('Detalle real de la geometría · iluminación por cara, misma orientación');fig.savefig(D/'R13_01H_Hexagono.png',dpi=200)
