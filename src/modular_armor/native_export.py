"""Build native body prototype from local editable profile and seat parameters."""
import argparse,json
from pathlib import Path
import cadquery as cq
from .body_native import BodyProfile,inset_profiles,hollow_body,rear_seat

def export(profile_path,seat_path,out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    p=[BodyProfile(q['z'],tuple(map(tuple,q['points']))) for q in json.loads(Path(profile_path).read_text())]
    outer,inner,s=hollow_body(p,inset_profiles(p))
    for name,shape in [('Body_outer',outer),('Body_cavity',inner),('Body_open',s)]:
        cq.exporters.export(shape,str(out/(name+'.step')))
    magnets=[]
    for q in json.loads(Path(seat_path).read_text()):
        s,disk,tool=rear_seat(s,outer,q['x'],q['z'],q['floor']);magnets.append(disk)
    cq.exporters.export(s,str(out/'Body_native_R11.step'))
    cq.exporters.export(s,str(out/'Body_native_R11.stl'),tolerance=.045,angularTolerance=.15)
    a=cq.Assembly(name='Body native R11');a.add(s,name='Body',color=cq.Color(.79,.64,.47))
    for i,m in enumerate(magnets):a.add(m,name=f'Magnet_{i+1}',color=cq.Color(.3,.65,.85))
    a.save(str(out/'Body_R11_magnets.step'))
    return s

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('profiles');p.add_argument('seats');p.add_argument('out');a=p.parse_args();export(a.profiles,a.seats,a.out)
