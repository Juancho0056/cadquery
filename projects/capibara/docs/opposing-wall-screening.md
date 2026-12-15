# R13.04X: refuerzo de la superficie opuesta (rechazado)

Se identificaron 317 rayos críticos del lateral medial sobre V y sus impactos opuestos. A partir de esos puntos se seleccionaron vértices con normales orientadas hacia -X, se suavizó la distribución por conectividad y se protegieron los dos asientos y la muñeca. Se probaron radios 1,2/2 mm y amplitudes 0,4/0,8/1,2 mm. Las seis variantes iniciales producen cambios de orientación superiores al límite del producto escalar de normales.

La variante de radio 2 mm/amplitud 0,8 mm se limitó adaptativamente hasta que no hubo cambios de orientación rechazados. Se detectaron 175 y 174 nuevas penetraciones de vértices en las uniones izquierda y derecha; se descarta pese a la mejora local. Un segundo ensayo acota el desplazamiento con la menor distancia firmada a vecinos de ambos lados menos una guarda de 0,12 mm, multiplicada por 0,8. No detecta nuevas penetraciones de vértices; la distancia mínima muestreada a las uniones queda en 0,126/0,120 mm. Sin embargo, el percentil 5 global independiente empeora de 1,072 a 1,028 mm y la fracción de medidas inferiores a 0,8 mm sube de 3,45 a 3,64 %. Se descarta también.

Se examinaron las caras afectadas frente a caras no adyacentes con cajas solapadas y vtkTriangle.TrianglesIntersect; cero pares detectados antes/después en ambos ensayos. No se certifican autointersecciones entre caras adyacentes, triángulos no afectados, contactos de vecinos ni espesores reales. El muestreo pareado no garantiza espesor; conserva los rayos que siguen siendo válidos y registra pérdidas explícitamente.

No se modifica la unión dorada, la postura, los asientos ni los encastres. V permanece como candidato, no aprobado para imprimir. El límite práctico es la geometría de contacto entre ambas piezas: antes de rediseñar se requiere mapear la interfaz y distinguir superficies que pueden modificarse de las aprobadas.

## Reproducción

Python 3.11+, NumPy, SciPy, VTK:
```bash
python projects/capibara/tools/screen_opposing_wall.py /ruta/Capibara_R13_04S_Blender_Completo.zip /ruta/opposing_screen
```
Los ensayos locales se ejecutaron; el CLI integra los métodos y falta repetirlo desde un clon. Solo emite un informe, no geometría de producción. GitHub conserva el código y resultados; los binarios y Blender siguen pendientes. No persistir archivos en biblioteca ni espacios ChatGPT.
