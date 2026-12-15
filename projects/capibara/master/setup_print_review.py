"""Blender 4.1+/5.x: separate review scenes, no edits to assembled master."""
from pathlib import Path
import bpy, numpy as np, hashlib, json, math

def run():
    space=bpy.context.space_data
    text=space.text if space and space.type=='TEXT_EDITOR' else None
    folder=(Path(bpy.path.abspath(text.filepath)) if text and text.filepath else Path(__file__)).resolve().parent
    path=folder/'R13_02D_Pechera.npz'
    report=json.loads((folder/'R13_02D_Validacion.json').read_text(encoding='utf-8'))
    if hashlib.sha256(path.read_bytes()).hexdigest()!=report['geometry_sha256']:
        raise ValueError('Geometría D no coincide con el informe de validación')
    with np.load(path,allow_pickle=False) as d:
        v=d['vertices'].astype(float); f=d['faces']
    scenes=[]
    for angle,label in [(-20,'A_menos20'),(35,'B_mas35')]:
        r=math.radians(angle);c,s=math.cos(r),math.sin(r)
        R=np.array([[1.,0.,0.],[0.,c,-s],[0.,s,c]])
        w=v@R.T;w[:,2]-=w[:,2].min();w[:,:2]-=(w[:,:2].min(0)+w[:,:2].max(0))/2
        scene=bpy.data.scenes.new('R13_02D_Impresion_'+label)
        scene.unit_settings.system='METRIC';scene.unit_settings.scale_length=.001;scene.unit_settings.length_unit='MILLIMETERS'
        mesh=bpy.data.meshes.new('Pechera_D_'+label);mesh.from_pydata(w.tolist(),[],f.tolist());mesh.update()
        ob=bpy.data.objects.new('Armor_Chest_R13_02D_'+label,mesh);scene.collection.objects.link(ob)
        ob.color=(.65,.43,.10,1);ob['inclinacion_X_grados']=angle;ob['estado']='Candidata experimental; sin autorización de producción'
        ob['geometria_sha256']=report['geometry_sha256'];ob['unidad_coordenadas']='mm'
        for face in mesh.polygons:face.use_smooth=False
        data=next(x for x in report['orientation'] if x['tilt_x_deg']==angle)
        for k,val in data.items():ob[k]=val
        scene['nota']='Solo contiene la pechera D orientada. Geometría intacta; sin soportes permanentes. Validar laminado.'
        scenes.append(scene)
    if bpy.context.window:
        bpy.context.window.scene=scenes[0]
        ob=scenes[0].objects[0];ob.select_set(True);bpy.context.view_layer.objects.active=ob
    print('Escenas creadas: '+', '.join(s.name for s in scenes))
    return scenes

if __name__=='__main__':run()
