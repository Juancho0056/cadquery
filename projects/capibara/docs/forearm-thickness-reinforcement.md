# R13.04U: diagnóstico y refuerzo localizado de antebrazos (experimental)

Se midieron las ocho mallas activas del ZIP R13.04S, no los candidatos decimados. 40.000 muestras de área por pieza; rayos hacia dentro según la normal de cada cara, con aceptación de primer impacto si la normal opuesta tiene producto escalar menor que -0,5. Esto mide cuerdas direccionales, no certifica espesor mínimo; aristas, contactos y superficies superpuestas pueden sesgar los resultados. Los rayos descartados no se contabilizan como espesor adecuado.

Los antebrazos tienen percentil 5 cercano a 0,79 mm y percentil 1 cercano a 0,34 mm. Son la prioridad. Las uniones y hombreras tienen percentil 5 alrededor de 1,80 mm; manos alrededor de 2,70 mm. No modificar la postura aprobada de las hombreras.

El ensayo R13.04U desplaza solo una región de la cara exterior +Y de los antebrazos, con transición suave en X/Z/Y y desplazamiento máximo 1 mm. A diferencia de engrosar toda la pieza, no toca los vértices de las esferas de exclusión de radio 5,5 mm en los centros de los dos asientos conocidos, ni la región de muñeca z<35. Esta elección modifica intencionalmente la silueta exterior local; requiere revisión visual. 9.742 vértices por lado; se conservan 286.672 caras por pieza. El derecho es reflejo exacto del izquierdo. No hubo inversión detectada por producto escalar de normales de caras afectadas.

En la región +Y seleccionada, muestras independientes antes/después: mediana 1,1518 -> 1,7107 mm; fracción de muestras válidas por debajo de 0,8 mm: 29,95 % -> 16,93 %. Aún existen zonas demasiado delgadas. Se examinó la distancia firmada de los vértices desplazados en posiciones intermedia y final frente a las tres piezas vecinas de cada brazo; no se detectaron nuevas penetraciones de vértices previamente exteriores. No es prueba de no colisión de triángulos, de barrido completo ni de ajuste al cuerpo.

## Reproducir
Python 3.11+, NumPy, VTK.
```bash
python projects/capibara/tools/audit_arm_thickness.py /ruta/Capibara_R13_04S_Blender_Completo.zip /ruta/thickness
python projects/capibara/tools/reinforce_forearms.py /ruta/Capibara_R13_04S_Blender_Completo.zip /ruta/forearm_candidate
```
Se ejecutaron localmente los algoritmos de diagnóstico y deformación, y el control de colisión de ambos lados. El CLI publicado reúne esos ensayos; falta repetirlo en clon limpio. No se ha ejecutado Blender, no se ha corregido toda la carcasa ni se ha validado laminado. No reutilizar la decimación anterior sin volver a comprobar espesor y asientos tras el refuerzo.

Los resultados y el constructor están en GitHub; los binarios no se han cargado. No usar biblioteca ni espacios de ChatGPT como persistencia. No imprimir el candidato.
