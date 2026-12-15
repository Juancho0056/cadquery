from pathlib import Path
D=Path(__file__).resolve().parent
exec((D/'build_arms04c.py').read_text().split('G=load(')[0])
rows=[]
for side in 'LR':
 s=next(x for x in read('R12C21A_Report.json')['arm_proposed_seats'] if x['name']=='arm_'+side);c=np.array(s['center']);n=np.array(s['normal']);R=np.stack([n,[0.,1.,0.],np.cross(n,[0.,1.,0.])],axis=1)
 A=load(f'Brazal_{side}_ensamblaje.npz');S=load(f'R13_04D_Hombrera_{side}.npz');G=load(f'R13_04D_Guante_{side}.npz');aa=[((v-c)@R,f) for v,f in [A,S,G]];vv=np.concatenate([v for v,f in aa]);h=.16;lo=vv.min(0)-2.1+np.array([.0021,.0037,.0053]);hi=vv.max(0)+2.1;shape=tuple(np.ceil((hi-lo)/h).astype(int)+1)
 am,sm,gm=[raster(v,f,lo,h,shape) for v,f in aa];obs={name:body(name) for name in ['Body_upper','Body_lower','Hand_'+side]};obs.update({'Pechera':load('R13_02D_Pechera.npz'),'Correa':load('Correa_ensamblaje.npz'),'Espaldar_ref':armor('P03_02','R12C20B_Espalda.npz'),'Casco':armor('P01_01','R12C19J4_Casco.npz'),'Mascara':armor('P01_02','R12C19J3_Mascara.npz'),'Lateral_ref':armor('P03_03' if side=='L' else 'P03_04','armadura_original/'+('P03_03' if side=='L' else 'P03_04')+'.npz')});ob=np.zeros(shape,bool)
 for v,f in obs.values():ob|=raster((v-c)@R,f.astype(np.int32),lo,h,shape)
 swept=np.maximum.accumulate(ob[::-1],axis=0)[::-1];clear=edt(~swept)*h>.42;sm0=sm.sum();gm0=gm.sum();sm&=clear;gm&=clear
 print(side,'shoulder remaining',sm.sum()/sm0,'glove remaining',gm.sum()/gm0,'union overlaps', (am&sm).sum()*h**3,(am&gm).sum()*h**3,flush=True)
 mask=am|sm|gm;lab,nlab=label(mask);counts=np.bincount(lab.ravel());counts[0]=0;main=lab==counts.argmax();discarded=int(mask.sum()-main.sum());mask=main
 field=gaussian_filter((edt(mask)-edt(~mask))*h,.65);xx=lo[0]+np.arange(shape[0])*h;yy=lo[1]+np.arange(shape[1])*h;zz=lo[2]+np.arange(shape[2])*h;rad=np.sqrt(yy[None,:,None]**2+zz[None,None,:]**2);ax=xx[:,None,None];cut=np.minimum(np.minimum(3.10-rad,5.0-ax),ax+2.0);field=np.minimum(field,-cut)
 verts,faces,_,_=marching_cubes(field,0,spacing=(h,h,h),allow_degenerate=False);verts=(verts+lo)@R.T+c;m=trimesh.Trimesh(verts,faces,process=False);trimesh.repair.fix_normals(m);parts=m.split(only_watertight=False);print('components',len(parts),'discarded',discarded,flush=True)
 assert m.is_watertight and m.is_winding_consistent and len(parts)==1
 np.savez_compressed(D/f'Brazo_Completo_{side}_R13_04D.npz',vertices=m.vertices,faces=m.faces)
 row={'side':side,'source_shoulder':'P06_02' if side=='L' else 'P06_01','source_glove':'P06_07' if side=='L' else 'P06_08','shoulder_scale':.78,'glove_scale':1.,'voxel_mm':h,'shoulder_retained_fraction':float(sm.sum()/sm0),'glove_retained_fraction':float(gm.sum()/gm0),'overlap_shoulder_base_mm3':float((am&sm).sum()*h**3),'overlap_glove_base_mm3':float((am&gm).sum()*h**3),'discarded_voxels':discarded,'bounds':m.bounds.tolist(),'dimensions':m.extents.tolist(),'volume':float(m.volume),'vertices':len(m.vertices),'faces':len(m.faces),'watertight':m.is_watertight,'winding':m.is_winding_consistent,'components':1,'clearance_target_mm':.42};rows.append(row)
(D/'R13_04D_Report.json').write_text(json.dumps(rows,indent=2))
