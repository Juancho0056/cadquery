"""CAD12 raised, tapered armor panels. Coordinates in assembly millimeters."""
import cadquery as cq

# (z, outer base x, half-width, projection), outside is -X.
PROFILES={
 'wrist':[(41.3,-58.,2.5,.06),(42.1,-58.,3.6,.48),(47.6,-58.,3.6,.48),(49.2,-58.,2.6,.06)],
 'gold':[(53.15,-46.4554,3.8,.06),(53.8,-46.2622,5.1,.45),(55.8,-45.6676,5.1,.45),(56.45,-45.4743,4.1,.06)],
 'shoulder':[(61.05,-53.7061,3.4,.06),(61.8,-53.5780,4.5,.55),(64.6,-53.1,4.15,.55),(67.9,-50.5674,2.9,.48),(68.55,-50.0686,2.3,.06)],
}
def panel(rows):
    wires=[]
    for z,x,y,h in rows:
        b=min(.48,y*.2)
        pts=[(x+.22,-y),(x-h*.32,-y),(x-h,-y+b),(x-h,y-b),(x-h*.32,y),(x+.22,y)]
        wires.append(cq.Workplane('XY',origin=(0,0,z)).polyline(pts).close().val())
    return cq.Solid.makeLoft(wires,ruled=True)
def refine(name,s):
    p=panel(PROFILES[name]);overlap=s.intersect(p).Volume()
    if overlap<=.2:raise ValueError('Disconnected panel '+name)
    out=s.fuse(p).clean()
    if not out.isValid() or len(out.Solids())!=1 or out.Volume()<=s.Volume():raise ValueError('Invalid panel '+name)
    if s.cut(out).Volume()>1e-5:raise ValueError('Baseline material removed '+name)
    return out
