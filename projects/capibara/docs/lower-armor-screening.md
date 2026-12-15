# Armadura inferior: compactación y cribado de reducción

Los tres NPZ activos R13.05A/R13.06A pasan de 9.641.482 a 7.932.317 bytes conservando los 1.132.670 triángulos, pivotes y coordenadas locales float32. La pieza amarilla R12C20C sigue intacta y no está aprobada: su informe advierte que la cavidad original de 4,61 mm está deformada.

Primera prueba de reducción con VTK QuadricDecimation y preservación de volumen:
- Bota izquierda: 461.308 -> 184.522 caras. El intento del 80 % se rechaza por aristas de frontera/no manifold.
- Bota derecha: 461.336 -> 92.266 caras. Pasa el cribado de distancia muestreada, volumen y aristas/Euler.
- Correa: se rechazan ambos intentos. La característica de Euler original es -37, con todas las aristas de incidencia dos y sin vértices sin uso, caras duplicadas o de área cero. Esto es un indicio de topología singular o no orientable; diagnosticar enlaces de vértices y orientación antes de reparar. No equivale a demostrar la causa exacta.

El candidato de botas es experimental. El muestreo de superficies no es una cota Hausdorff certificada; aristas cerradas y Euler tampoco certifican ausencia de autointersecciones ni espesor ni ajuste magnético. Conservar originales, validar interfaces locales y espesores en Blender antes de sustituir piezas. No se ha modificado el espaldar.

## Reproducción
Python 3.11+, NumPy, VTK; ejecutar desde clon autenticado con ZIP original:
```bash
python projects/capibara/tools/compact_lower.py /ruta/Capibara_R13_04S_Blender_Completo.zip /ruta/lower
python projects/capibara/tools/screen_decimation.py /ruta/lower/P05_02.npz /ruta/boot_L
python projects/capibara/tools/screen_decimation.py /ruta/lower/P05_03.npz /ruta/boot_R
python projects/capibara/tools/screen_decimation.py /ruta/lower/P05_01.npz /ruta/belt
```
El algoritmo de cribado publicado generaliza el ensayo local; falta ejecutar el CLI publicado desde un clon. Los resultados medidos están en el informe JSON. No subir binarios a ChatGPT Library ni Space; la carga Git LFS y reconstrucción integral siguen pendientes.
