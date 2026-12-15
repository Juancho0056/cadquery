# R13.04S: reducción controlada de brazos
Se ensayaron siete NPZ fuente en coordenadas del ensamblaje con VTK 9.6.2. La referencia R13.04S del antebrazo derecho es espejo exacto del izquierdo; el candidato derecho se deriva por reflexión X y cambio de orientación de caras, no por otro ensayo. Resultado proyectado en ocho objetos: 2.269.192 -> 611.880 caras. Siete NPZ de candidato: 4.473.385 bytes. No se reemplazaron los maestros.

Pruebas: aristas de dos incidencias, abanicos de vértices conectados, orientación de aristas, una componente, Euler idéntico, sin caras de área cero ni vértices sin uso. Distancia bidireccional muestreada (todos los vértices, hasta 12.000 centroides y 12.000 puntos medios por dirección). Límite global 0,05 mm; en esferas de 6 mm alrededor de referencias de alojamientos P/J2 y centros de muñeca, 0,02 mm; variación de volumen <= 0,5 %. Máxima desviación aceptada 0,014340 mm. Los centros son regiones de cribado aproximadas, no una certificación de tolerancia del alojamiento ni de espesor. Los intentos al 80 % de antebrazo y unión izquierda se rechazan por distancia regional y global, respectivamente.

Reproducir en Python 3.11+, NumPy, SciPy, VTK 9.6.2:
```bash
python projects/capibara/tools/screen_arms.py /ruta/Capibara_R13_04S_Blender_Completo.zip /ruta/arms_screen Hombrera L
```
Repetir Hombrera R, Union L/R, Mano L/R y Antebrazo L. El CLI incorpora controles de entrada adicionales al ensayo local. No ejecutar Antebrazo R: su candidato se deriva del izquierdo.

Pendiente: verificación geométrica de cavidades con rayos y pruebas de colisión, espesores, autointersecciones y equivalencia en Blender (las manos y uniones M son datos fuente, no Shape Keys evaluadas). La simplificación no repara paredes delgadas ni cortes. No publicar como versión de impresión. Los binarios aún no están en Git LFS; código e informe sí quedan en GitHub. No usar Library/Space como almacenamiento.
