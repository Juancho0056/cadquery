"""CAD26 independent faceted waist armor and visual lower rear plate, assembly mm."""
import cadquery as cq
import numpy as np
# Support distances in 24 directions, sampled from original body at each height ±0.5 mm.
# Includes 0.65 mm nominal offset and bilateral regularization.
ROWS=[(11,[23.603,23.826,23.023,23.888,24.443,24.384,23.476,24.384,24.443,23.888,23.023,23.826,23.603,22.369,23.012,23.744,24.244,24.573,24.706,24.573,24.244,23.744,23.012,22.369]),(14,[25.843,25.888,26.877,27.979,28.545,28.266,27.135,28.266,28.545,27.979,26.877,25.888,25.843,26.766,27.565,27.998,28.185,28.254,28.293,28.254,28.185,27.998,27.565,26.766]),(17,[28.766,28.63,29.537,30.685,31.285,30.884,29.543,30.884,31.285,30.685,29.537,28.63,28.766,29.749,30.444,30.658,30.566,30.384,30.332,30.384,30.566,30.658,30.444,29.749]),(20,[30.788,30.552,31.367,32.529,33.147,32.705,31.238,32.705,33.147,32.529,31.367,30.552,30.788,31.778,32.377,32.446,32.146,31.752,31.702,31.752,32.146,32.446,32.377,31.778]),(22.8,[32.133,31.831,32.574,33.69,34.316,33.888,32.381,33.888,34.316,33.69,32.574,31.831,32.133,33.108,33.649,33.627,33.17,32.621,32.66,32.621,33.17,33.627,33.649,33.108]),(24,[32.581,32.259,32.975,34.063,34.694,34.272,32.759,34.272,34.694,34.063,32.975,32.259,32.581,33.551,34.074,34.025,33.503,32.918,33.467,32.918,33.503,34.025,34.074,33.551]),(26,[33.195,32.839,33.516,34.555,35.184,34.774,33.267,34.774,35.184,34.555,33.516,32.839,33.195,34.159,34.658,34.563,33.96,33.247,33.799,33.247,33.96,34.563,34.658,34.159]),(27,[33.44,33.068,33.735,34.748,35.371,34.968,33.459,34.968,35.371,34.748,33.735,33.068,33.44,34.406,34.899,34.783,34.144,33.387,33.921,33.387,34.144,34.783,34.899,34.406])]
N=24
A=np.arange(N)*2*np.pi/N
NORMALS=np.c_[np.cos(A),np.sin(A)]
def outline(h):
 return [tuple(np.linalg.solve(NORMALS[[i,(i+1)%N]],np.array(h)[[i,(i+1)%N]])) for i in range(N)]
def loft(rows,offset):
 return cq.Solid.makeLoft([cq.Workplane('XY',origin=(0,0,z)).polyline(outline(np.array(h)+offset)).close().val() for z,h in rows],ruled=True)
def prism_yz(p):return cq.Workplane('YZ').polyline(p).close().extrude(80,both=True).val()
def belt():
 rows=ROWS
 s=loft(rows,2.8).cut(loft([(10,rows[0][1]),*rows,(28,rows[-1][1])],0)).clean()
 s=s.cut(cq.Workplane('XZ').polyline([(-60,0),(-60,14.5),(-18,14.5),(-12,11.4),(12,11.4),(18,14.5),(60,14.5),(60,0)]).close().extrude(80,both=True).val()).clean()
 s=s.cut(prism_yz([(-60,23.0),(-19,23.0),(-12,26.5),(12,26.5),(19,23.4),(60,23.4),(60,35),(-60,35)])).clean()
 for i in range(0,24,2):
  n=NORMALS[i];t=np.array([-n[1],n[0]]);ws=[]
  for z,d,w in [(17,.65,2.4),(17.6,1.25,2.8),(20.8,1.25,2.8),(21.4,.65,2.4)]:
   h=np.interp(z,[r[0] for r in rows],[r[1][i] for r in rows])+2.8
   pts=[tuple(n*(h+off)+t*dx) for off,dx in [(-.5,-w),(-.5,w),(d,w),(d,-w)]]
   ws.append(cq.Workplane('XY',origin=(0,0,z)).polyline(pts).close().val())
  p=cq.Solid.makeLoft(ws,ruled=True)
  if s.intersect(p).Volume()>.01:s=s.fuse(p).clean()
 if not s.isValid() or len(s.Solids())!=1:raise ValueError('Invalid belt')
 return s
# Visual-only rear lower plate. Its magnet interface is deliberately not cut.
YELLOW_ROWS=[(24.1,4.8,[30.6,31.4,32.25]),(25.2,7.1,[30.8,31.7,32.5,33.0]),(27.0,7.5,[31.2,32.0,32.9,33.4]),(28.6,6.6,[31.5,32.2,33.0,33.5]),(29.65,5.1,[31.7,32.5,33.3])]
def yellow():
 wires=[]
 for z,w,ys in YELLOW_ROWS:
  xs=np.linspace(-w,w,9);a=np.interp(abs(xs),np.linspace(0,w,len(ys)),ys)
  b=a+np.array([2.1,2.6,2.8,3.0,3.0,3.0,2.8,2.6,2.1]);pts=list(zip(xs,a))+list(zip(xs[::-1],b[::-1]))
  wires.append(cq.Workplane('XY',origin=(0,0,z)).polyline(pts).close().val())
 s=cq.Solid.makeLoft(wires,ruled=True).clean()
 if not s.isValid() or len(s.Solids())!=1:raise ValueError('Invalid yellow plate')
 return s
def belt_colors(v,f):
 q=np.asarray(v)[np.asarray(f)].mean(1);z=q[:,2];out=np.zeros(len(f),dtype=np.uint8)
 for i in range(0,24,2):
  n=NORMALS[i];t=np.array([-n[1],n[0]])
  h=np.interp(z,[r[0] for r in ROWS],[r[1][i] for r in ROWS])+2.8
  out[(z>=17)&(z<=21.4)&(np.abs(q[:,:2]@t)<=2.8+1e-5)&((q[:,:2]@n)>h+.3)&((q[:,:2]@n)<h+1.3)]=1
 return out
