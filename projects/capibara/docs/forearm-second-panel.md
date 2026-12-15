# R13.04V: segundo refuerzo exterior de antebrazos

El experimento parte del refuerzo +Y R13.04U y agrega un refuerzo suave en el panel -Y, calculado sobre la geometría S original. Se mantiene una zona de exclusión de radio 5,5 mm alrededor de los dos centros de asientos y una transición adicional de 2 mm; se protege la muñeca por debajo de z=35 mm. El desplazamiento de los dos paneles no se suma sobre los mismos vértices. Se deja intacta la región medial X+ cercana a x=-35 mm hasta comprobar la holgura con el cuerpo.

Se ensayaron amplitudes de 0,65, 1,0 y 1,4 mm. El candidato de 1,0 mm obtiene la menor fracción global de cuerdas inferiores a 0,8 mm: S 5,30 %, U 4,10 %, V 3,45 %. Percentil 5 global: 0,789 -> 0,946 -> 1,072 mm. En el panel -Y, el percentil 5 pasa de 0,555 (S) a 1,222 mm (V). Son muestras independientes, con diferente número de rayos válidos; no son mediciones pareadas ni certificación de espesor mínimo.

Se añaden 6.657 vértices desplazados al refuerzo U, 16.399 en total por pieza, sin eliminar caras ni alterar vértices protegidos. El control incremental de los vértices desplazados frente a las tres piezas vecinas de cada lado, en posiciones intermedia/final, no detectó nuevas penetraciones de puntos anteriormente exteriores. Esto no certifica colisiones de triángulos ni holgura del cuerpo. La silueta exterior cambia intencionalmente hasta 1 mm. Las hombreras, manos y uniones no se alteran.

## Reproducción
Python 3.11+, NumPy, VTK:
```bash
python projects/capibara/tools/reinforce_forearms_v.py /ruta/Capibara_R13_04S_Blender_Completo.zip /ruta/forearms_V
```
Las operaciones y mediciones se ejecutaron localmente. El CLI publicado reúne esas operaciones; no se ejecutó ese archivo exacto desde un clon. No reemplazar el maestro original ni decimar antes de resolver zonas residuales y validar montaje. GitHub conserva algoritmo e informe; el ZIP de entrada y binarios todavía no están publicados. No utilizar biblioteca ni espacios ChatGPT como almacenamiento.
