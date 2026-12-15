# Correa R13.06A: reparación de vértices singulares y simplificación

El análisis de enlaces de vértices en el NPZ original detectó 33 vértices singulares: 29 con dos abanicos desconectados y 4 con tres. Todas las aristas tenían dos incidencias, de modo que el control anterior no los detectaba. Separar los abanicos añade 37 vértices coincidentes sin cambiar las coordenadas de los triángulos. Euler cambia de -37 a 0, con una sola componente de caras y orientación coherente de aristas.

Después, VTK 9.6.2 QuadricDecimation al 80 % con preservación de volumen produjo 42.004 triángulos, 21.002 vértices y posiciones únicas. El máximo de distancia superficial muestreada en ambos sentidos fue 0,018572 mm, el cambio de volumen 0,004624 %. El NPZ experimental ocupa 472.987 bytes frente a 3.258.209 bytes originales. La geometría sigue en coordenadas del ensamblaje, no locales.

Esto es una reparación combinatoria seguida de una simplificación experimental. Los contactos coincidentes de la reparación sin decimar no prueban una superficie embebida válida. La ausencia de vértices singulares y de posiciones duplicadas del candidato no descarta autointersecciones, paredes finas ni pérdida de ajuste. No se aprueba para imprimir ni reemplaza al maestro.

## Reproducción
Python 3.11+, numpy, scipy y vtk (ensayo local 9.6.2).
```bash
python projects/capibara/tools/repair_belt.py /ruta/Capibara_R13_04S_Blender_Completo.zip /ruta/belt_candidate
```
El CLI publicado empaqueta los métodos del ensayo local; falta validarlo de forma independiente. GitHub conserva código e informe. Los binarios no se han publicado en Git LFS. No utilizar ChatGPT Library ni Space para persistirlos.
