from pathlib import Path
D=Path(__file__).resolve().parent
exec((D/'rebuild_R13_01.py').read_text().split('orig=armor')[0])
import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection

def get(name):
 d=np.load(D/name);return d['vertices'],d['faces']
def render(ax,M,view, title):
 v,f=M;m=trimesh.Trimesh(v,f,process=False);d=np.array(view,float);d/=np.linalg.norm(d);u=np.cross(np.array([0,0,1.]),d);u/=np.linalg.norm(u);w=np.cross(d,u);uv=np.c_[v@u,v@w];dep=(v@d)[f].mean(1);n=m.face_normals;light=d*.75+w*.5-u*.35;light/=np.linalg.norm(light);lum=np.clip(n@light,0,1);colors=(.35+.65*lum[:,None])*np.array([.87,.68,.29]);sel=np.argsort(dep);ax.add_collection(PolyCollection(uv[f[sel]],facecolors=colors[sel],edgecolors='face',linewidths=.12));ax.autoscale_view();ax.set_aspect('equal');ax.axis('off');ax.set_title(title,fontsize=11)
fig,axs=plt.subplots(2,4,figsize=(15,7),layout='constrained');m0=get('R13_01C_Pechera.npz');m1=get('R13_01D_Pechera.npz') if (D/'R13_01D_Pechera.npz').exists() else get('R13_01D_Carcasa.npz')
for i,(m,name) in enumerate([(m0,'C'),(m1,'D')]):
 for j,(d,label) in enumerate([((0,-1,0),'Frente'),((1,-.2,.1),'Lateral'),((0,1,0),'Interior'),((1,.6,.3),'Interior 3/4')]):render(axs[i,j],m,d,f'R13.01{name} · {label}')
fig.suptitle('Comparación de las mallas reales · carcasa de espesor normal y laterales recortados');fig.savefig(D/'R13_01D_Comparacion.png',dpi=180)
