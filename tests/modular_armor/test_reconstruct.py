import trimesh as tm
from modular_armor.reconstruct import measure,build

def test_measured_cylinder():
    m=tm.creation.cylinder(radius=10,height=12,sections=128)
    p=measure(m,step=2,count=64);s=build(p)
    assert s.isValid() and len(s.Solids())==1
    b=s.BoundingBox();assert abs(b.xlen-20)<.03 and abs(b.ylen-20)<.03 and abs(b.zlen-12)<.01
