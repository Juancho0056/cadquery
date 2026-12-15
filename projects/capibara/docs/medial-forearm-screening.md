# R13.04W: evaluación del lateral medial (rechazada)

Se reconstruyó V a partir de S y se examinó la región X+ del antebrazo izquierdo y su reflejo. Para el cuerpo se usaron los OBJ locales más assembly_origin_mm de Body_validation.json, con controles nominales en cero, triangulando por abanico. Los vecinos de armadura corresponden a las mallas activas R/M en coordenadas del ensamblaje. No es la escena evaluada de Blender.

En 9.352 vértices de la región, las distancias firmadas mínimas previas son 0,348 mm respecto a Body_upper y 0,097 mm respecto a la unión izquierda. No se detectaron vértices negativos en ese subconjunto. Se ensayó un desplazamiento medial limitado por min(distancias de ambos lados) - 0,6 mm, multiplicado por 0,85, sin mover los puntos ya por debajo de la guarda. La guarda es una decisión conservadora del ensayo, no una holgura física aprobada.

Amplitudes 0,5 / 0,8 / 1 mm; las tres desplazan 5.584 vértices y no presentan inversiones de normales de caras detectadas. Las tres reducen el percentil 5 medial respecto a V (0,286 mm). Se añadieron comparaciones pareadas con las mismas caras y coordenadas baricéntricas, recalculando normales y rayos en cada geometría. En el ensayo 0,5 mm, 40 rayos mediales comunes cruzan el umbral de 0,8 mm hacia arriba, ninguno hacia abajo, pero 65 rayos previamente válidos dejan de serlo y se detectan 7 nuevos rayos críticos globales. No se promueve ninguna variante, aunque algunos indicadores globales mejoran.

Los valores de setup_body.py confirman especificaciones nominales del maestro: diámetro 6 mm, espesor 2,7 mm, slot_width 6,2 mm y slot_gap 2,8 mm. No son una medición física y slot_gap no debe reinterpretarse automáticamente como profundidad de todos los asientos.

## Reproducción

```bash
python projects/capibara/tools/screen_medial_forearm.py /ruta/Capibara_R13_04S_Blender_Completo.zip /ruta/medial_screen
```

Los ensayos de NumPy/VTK se ejecutaron localmente; el CLI integra dichos métodos y no se ha repetido desde un clon. No emite ninguna geometría de producción. Se mantienen V y el maestro histórico intactos. Próximo enfoque: identificar superficies internas y externas en pares, rediseñar localmente las secciones con holgura insuficiente y validar colisiones de triángulos y laminado antes de aprobar. Sin Blender ni binarios publicados, no certificar impresión. No almacenar en biblioteca ni espacios de ChatGPT.
