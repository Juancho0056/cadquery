"""Screen paired seat relocation on sampled outward rays; no mesh edits. Units mm."""
import numpy as np

def screen_pair(body, shell, radii, shift=0., wall=1.6, clearance=.4, gap_limit=4.):
    """Body rows [outer_end, outer_start]; shell rows sorted material intervals.
    Hypothetical body disk beneath preserved skin, armor carrier outside body.
    Unknown rays fail. Does not prove access, adhesion, global wall or collision.
    """
    body,shell,radii=map(lambda a:np.asarray(a,float),(body,shell,radii))
    if body.shape!=(len(radii),2) or shell.ndim!=3 or shell.shape[0]!=len(radii) or shell.shape[2]!=2 or not len(radii):raise ValueError('Invalid samples')
    if not np.isfinite([shift,wall,clearance,gap_limit]).all() or wall<=0 or clearance<0 or gap_limit<=0:raise ValueError('Invalid dimensions')
    if not np.isfinite(body).all() or not np.isfinite(radii).all() or np.any(radii<0) or np.any(body[:,0]<body[:,1]) or not np.all(np.isfinite(shell).any(axis=(1,2))):return {'screen_pass':False,'reason':'missing_rays'}
    valid=np.isfinite(shell).all(axis=2)
    if np.any(np.isfinite(shell).any(axis=2)!=valid) or np.any(valid&(shell[:,:,1]<shell[:,:,0])):return {'screen_pass':False,'reason':'invalid_intervals'}
    disk=radii<=3.1;foot=radii<=3.1+wall
    if not disk.any() or not foot.all():raise ValueError('Footprint mismatch')
    body_disk_face=float(body[disk,0].min()-wall)
    body_disk_back=body_disk_face-2.7
    opening=float(body[:,0].max()+clearance)
    end=opening+2.8+wall
    starts=np.where(disk,opening+2.8,opening)
    lo=shell[:,:,0]+shift;hi=shell[:,:,1]+shift
    outer=np.nanmax(hi,axis=1)
    overlap=np.where(valid,np.maximum(0,np.minimum(hi,end)-np.maximum(lo,starts[:,None])),0).sum(axis=1)
    reserve=float((outer-end).min());gap=float(opening+.1-body_disk_face)
    body_reserve=float((body_disk_back-body[disk,1]).min())
    contact=float(np.mean(overlap>.2))
    flags={'exterior':reserve>=0,'body_interval':body_reserve>=0,'contact':contact>=.5,'gap':gap<=gap_limit}
    return dict(screen_pass=all(flags.values()),flags=flags,opening_mm=opening,body_disk_center_mm=body_disk_face-1.35,armor_disk_center_mm=opening+1.45,nominal_gap_mm=gap,min_exterior_reserve_mm=reserve,min_body_interval_reserve_mm=body_reserve,contact_fraction=contact,samples=len(radii))


def optimize_entry(rows, final_z, nominal_y, tolerance=.3, slope_limit=.8, half_gap=1.4, wall_target=1.6):
    """Optimize straight oblique translation of a fixed-orientation disk.
    Each row is [t_lo, t_hi, interval_inner, interval_outer] at one sampled ray.
    Endpoints bound the swept axial extent. This is not a global collision test.
    """
    from scipy.optimize import linprog
    a=np.asarray(rows,float)
    if a.ndim!=2 or a.shape[1]!=4 or not len(a) or not np.isfinite(a).all():raise ValueError('Invalid sweep rows')
    if np.any(a[:,0]>a[:,1]) or np.any(a[:,2]>a[:,3]) or not np.isfinite([final_z,nominal_y,tolerance,slope_limit,half_gap,wall_target]).all() or min(tolerance,slope_limit)<0 or min(half_gap,wall_target)<=0:raise ValueError('Invalid sweep bounds')
    A=[]; B=[]
    for lo,hi,inner,outer in a:
        for t in (lo,hi):
            A.extend([[1,t-final_z,1],[-1,-(t-final_z),1]])
            B.extend([outer-half_gap,-inner-half_gap])
    res=linprog([0,0,-1],A_ub=A,b_ub=B,bounds=[(nominal_y-tolerance,nominal_y+tolerance),(-slope_limit,slope_limit),(None,None)],method='highs')
    if not res.success:raise ValueError('Optimization failed: '+res.message)
    y,slope,margin=map(float,res.x)
    return dict(final_y_mm=y,slope=slope,best_min_axial_wall_mm=margin,constraints=len(B),screen_pass=bool(margin>=wall_target-1e-8))
