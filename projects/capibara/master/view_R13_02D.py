from pathlib import Path
D=Path(__file__).resolve().parent
exec((D/'view_R13_01H.py').read_text().split('fig,axs=')[0])
B=get('R13_02B_Pechera.npz');N=get('R13_02D_Pechera.npz');r=read('R13_02D_Report.json');p=r['local_retopology'];import matplotlib.collections as mc
fig,ax=plt.subplots(2,3,figsize=(13,8),layout='constrained')
for i,(M,label) in enumerate([(B,'B · referencia'),(N,'D · cara reconstruida')]):
 for j,(d,title) in enumerate([((0,-1,0),'Frente'),((1,-1,.2),'Tres cuartos')]):render(ax[i,j],M,d,label+' · '+title)
 v,f=M
 if i==0:
  q=np.load(D/'R13_02D_Seleccion.npz');f=f[q['old_face_ids']]
 else:f=f[p['unchanged_faces']:]
 ax[i,2].triplot(v[:,0],v[:,2],f,lw=.33,color='#735321');ax[i,2].set_xlim(-9,8);ax[i,2].set_ylim(38,54);ax[i,2].set_aspect('equal');ax[i,2].set_title(label+' · topología local');ax[i,2].set_xlabel('X (mm)');ax[i,2].set_ylabel('Z (mm)')
fig.suptitle('Pechera original protegida · retopología exclusivamente en la cara del hexágono');fig.savefig(D/'R13_02D_Comparacion.png',dpi=145);plt.close(fig)
