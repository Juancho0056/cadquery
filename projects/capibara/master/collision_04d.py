from pathlib import Path
D=Path(__file__).resolve().parent
exec((D/'build_arms04c.py').read_text().split('G=load(')[0]);rows=read('R13_04D_Report.json');
for row in rows:
 side=row['side'];v,f=load(f'Brazo_Completo_{side}_R13_04D.npz');h=.25;lo=v.min(0)-1.1+np.array([.0013,.0027,.0041]);shape=tuple(np.ceil((v.max(0)+1.1-lo)/h).astype(int)+1);m=raster(v,f,lo,h,shape);old=raster(*load(f'Brazal_{side}_ensamblaje.npz'),lo,h,shape);neighbors={name:body(name) for name in ['Body_upper','Body_lower','Hand_'+side]};neighbors['Pechera']=load('R13_02D_Pechera.npz');neighbors['Correa']=load('Correa_ensamblaje.npz');neighbors['Espaldar_ref']=armor('P03_02','R12C20B_Espalda.npz');neighbors['Lateral_ref']=armor('P03_03' if side=='L' else 'P03_04','armadura_original/'+('P03_03' if side=='L' else 'P03_04')+'.npz');r={}
 for k,(vv,ff) in neighbors.items():
  ob=raster(vv,ff.astype(np.int32),lo,h,shape);r[k]={'candidate_overlap_voxels':int((m&ob).sum()),'prior_overlap_voxels':int((old&ob).sum())}
 row['collision_sampling_grid_mm']=h;row['collision_sampling']=r;print(side,r,flush=True)
(D/'R13_04D_Report.json').write_text(json.dumps(rows,indent=2))
