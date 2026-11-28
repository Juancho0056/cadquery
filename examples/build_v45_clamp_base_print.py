"""Extract user-owned original clamp parts for an unloaded fit prototype.
Preserve source geometry and build orientation. No source meshes committed.
"""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import tempfile
import zipfile
from xml.etree import ElementTree as ET

import numpy as np
import trimesh as tm

PARTS={
    2:("main clamp body","cuerpo","PETG"),
    4:("lower clamp","mordaza","PETG"),
    17:("main screw","tornillo_apriete","PETG"),
    19:("attachment locking screw","tornillo_retencion","PETG"),
    8:("TPU top pad","almohadilla_superior_TPU","TPU"),
    15:("TPU bottom pad","almohadilla_inferior_TPU","TPU"),
    10:("PLA top pad","almohadilla_superior_rigida","PETG"),
    6:("PLA bottompad","almohadilla_inferior_rigida","PETG"),
}

def extract(z,root,metadata,oid,expected):
    meta=metadata.find(f"./object[@id='{oid}']/metadata[@key='name']")
    if meta is None or meta.get("value")!=expected:
        raise ValueError(f"Unexpected source object {oid}")
    obj=root.find(f".//{{*}}object[@id='{oid}']")
    components=obj.findall(".//{*}component")
    if len(components)!=1:
        raise ValueError("Expected one original mesh component")
    c=components[0]
    if c.get("transform")!="1 0 0 0 1 0 0 0 1 0 0 0":
        raise ValueError("Unexpected component transform")
    path=next(v for k,v in c.attrib.items() if k.endswith("}path"))
    x=ET.fromstring(z.read(path.lstrip("/")))
    vertices=[[float(p.get(k)) for k in "xyz"] for p in x.findall(".//{*}vertex")]
    faces=[[int(p.get(k)) for k in ("v1","v2","v3")] for p in x.findall(".//{*}triangle")]
    mesh=tm.Trimesh(vertices=vertices,faces=faces,process=True)
    item=root.find(f".//{{*}}build/{{*}}item[@objectid='{oid}']")
    if item is None: raise ValueError("Missing source build orientation")
    a=np.array([float(v) for v in item.get("transform").split()]).reshape(4,3)
    rotation=a[:3].T
    if not np.allclose(rotation.T@rotation,np.eye(3),atol=1e-6) or not np.isclose(np.linalg.det(rotation),1):
        raise ValueError("Unexpected scaling or reflection")
    transform=np.eye(4)
    transform[:3,:3]=rotation
    mesh.apply_transform(transform)
    mesh.apply_translation(-mesh.bounds[0])
    return mesh

def validate(mesh,volume=None):
    if not mesh.is_volume or not mesh.is_watertight:
        raise ValueError("Source/export is not a closed oriented volume")
    if len(mesh.split(only_watertight=False))!=1:
        raise ValueError("Expected one connected solid")
    if volume is not None and abs(mesh.volume-volume)/volume>0.0001:
        raise ValueError("Volume changed during export")

def build(archive,folder,pads):
    folder=Path(folder)
    folder.mkdir(parents=True,exist_ok=True)
    dest=folder/"prototype_printable"
    if dest.exists(): shutil.rmtree(dest)
    report={"status":"BLOCKED","passed":False,"pads":pads,
            "source_sha256":hashlib.sha256(Path(archive).read_bytes()).hexdigest(),
            "scope":"Original clamp geometry; unloaded fit only. No strength or tube grip qualification.",
            "parts":{}}
    def save():
        (folder/"report.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    save()
    ids=[2,4,17,19]+([8,15] if pads=="tpu" else [10,6])
    with tempfile.TemporaryDirectory(dir=folder) as tmp, zipfile.ZipFile(archive) as z:
        tmp=Path(tmp)
        root=ET.fromstring(z.read("3D/3dmodel.model"))
        if root.get("unit","millimeter")!="millimeter": raise ValueError("Source must use mm")
        metadata=ET.fromstring(z.read("Metadata/model_settings.config"))
        for oid in ids:
            expected,name,material=PARTS[oid]
            row=report["parts"][name]={"source_id":oid,"source_name":expected,"material":material}
            try:
                mesh=extract(z,root,metadata,oid,expected)
                validate(mesh)
                volume=float(mesh.volume)
                mesh.export(tmp/(name+".stl"))
                (tmp/(name+".3mf")).write_bytes(tm.Scene(mesh).export(file_type="3mf"))
                for ext in ("stl","3mf"):
                    loaded=tm.load(str(tmp/(name+"."+ext)),force="mesh",process=True)
                    validate(loaded,volume)
                row.update(status="PASS",volume_mm3=volume,size_mm=mesh.extents.tolist(),
                           sha256={e:hashlib.sha256((tmp/(name+"."+e)).read_bytes()).hexdigest() for e in ("stl","3mf")})
            except Exception as exc:
                row.update(status="FAIL",reason=str(exc))
            save()
        if len(report["parts"])==len(ids) and all(r["status"]=="PASS" for r in report["parts"].values()):
            dest.mkdir()
            for file in tmp.iterdir():
                shutil.copy2(file,dest/file.name)
            report.update(status="UNLOADED_FIT_PROTOTYPE_ONLY",passed=True)
    save()
    return report

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("archive")
    p.add_argument("--pads",choices=("rigid","tpu"),default="rigid")
    p.add_argument("--output",default="out/v45_clamp_base_print")
    a=p.parse_args()
    r=build(a.archive,a.output,a.pads)
    print(json.dumps(r,indent=2))
    if not r["passed"]: raise SystemExit(1)
