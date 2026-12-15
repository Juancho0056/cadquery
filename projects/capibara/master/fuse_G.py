from pathlib import Path
import numpy as np,trimesh,json
D=Path(__file__).resolve().parent
exec((D/'audit_magnets.py').read_text().split('B=body')[0])
A=np.load(D/'R13_01G_Carcasa.npz');m=trimesh.Trimesh(A['vertices'],A['faces'],process=False);m.export(str(D/'G_shell.stl'))
seats=read('R13_01C_Report.json')['seats']
def solid(rings,c,n):
 F=frame(n);ang=np.arange(96)*np.pi/48;v=np.vstack([np.c_[r*np.cos(ang),r*np.sin(ang),np.full(96,z)] for z,r in rings]);v=v@F.T+c;faces=[]
 for i in range(1,95):faces.append([0,i+1,i]);faces.append([96*(len(rings)-1),96*(len(rings)-1)+i,96*(len(rings)-1)+i+1])
 for j in range(len(rings)-1):
  for i in range(96):a=j*96+i;b=j*96+(i+1)%96;faces.extend([[a,b,b+96],[a,b+96,a+96]])
 return trimesh.Trimesh(v,faces,process=False)
for j,s in enumerate(seats):
 c=np.array(s['center']);n=np.array(s['normal']);z=s['mouth_mm'];r=s['diameter_outer_mm']/2;f=s['floor_mm'];b=s['diameter_bore_mm']/2;ch=s['chamfer_mm'];base=s['base_mm'];solid([(z,r),(base,r)],c,n).export(str(D/f'G_boss{j}.stl'));solid([(-1,b+ch),(z,b+ch),(z+ch,b),(f,b)],c,n).export(str(D/f'G_cut{j}.stl'))
