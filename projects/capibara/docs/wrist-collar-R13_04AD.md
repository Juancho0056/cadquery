# R13.04AD — collar exterior reconstruido

Las vistas oblicuas AC muestran cresta vertical y transición deformada. Se descarta AC como base. AD parte de AA y elimina físicamente 7.649 caras del entorno anular; se genera un perfil circular de 192 segmentos y se conecta mediante triangulación restringida a los bordes originales. El diámetro funcional y fondo del imán se conservan; el resto de AA (323.735 caras) permanece exactamente igual. El perfil nuevo comprende radios 3,80 a 5,46 mm; cara exterior principal x=-59,14 mm. No cambia la unión ni el interior. El ensayo local generó 326.962 caras, malla cerrada, una componente y orientación coherente. Cero cambios en 640 primeras intersecciones de los asientos y base y 2.460 interiores respecto a AA. Cero pares no adyacentes detectados en 4.228 pruebas de caras nuevas. Muestreo frente a cinco vecinos por lado: ninguna distancia negativa; mínimo 4,154 mm. No implica certificación completa de colisiones.

## Abrir
En la raíz del clon actualizado:
```powershell
git pull --ff-only
py -m pip install "shapely>=2.1"
py projects/capibara/tools/build_wrist_R13_04AD.py
```
Requiere AA generado y NumPy, VTK y trimesh instalados anteriormente. Luego Blender > Scripting > Open > projects/capibara/tools/preview_wrist_R13_04AD.py > Alt+P. Cuatro cámaras: S fijo a la izquierda y AD a la derecha. No se sobreescribe ninguna geometría. El constructor reproduce el ensayo local y verifica malla, rayos y nuevas intersecciones; la ejecución conjunta de CLI y Blender sigue pendiente. No se publica binario ni se usa Library/Space.

AD solo corrige collar. El frente AA conserva redondeo, quedan pendientes los paneles hard-surface, la textura interior y la base con desviación AA/S. No aprobado para impresión.
