# R13.02D — Retopología localizada del hexágono

Extraer el ZIP completo en una carpeta nueva. Ejecutar `setup_master.py` en Blender; guardar como .blend. `ENABLE_R13_02D=False` recupera B. C se descarta y no es dependencia de esta revisión.

Se reemplaza solamente la cara exterior del hexágono, usando el borde real de B (139 vértices fijos), triangulación restringida y una superficie ajustada a muestras del original. 1.313 caras sustituidas por 1.623. Las otras 101.601 caras permanecen idénticas en coordenadas y orden local. Grupos editables `Hexagono_superficie` y `Hexagono_union_protegida`. Se conservan las normales de las caras no intervenidas y se usa sombreado suave de Blender en las nuevas.

Desviación RMS respecto al ajuste de referencia: 0,008182 → 0,002512 mm; desplazamiento axial máximo muestreado 0,04028 mm. Silueta y cotas globales intactas en el muestreo. Malla cerrada, un componente; Euler -80 heredado. Holgura mediana 1,8105 mm, sin penetraciones axiales detectadas. Los fondos de imán se conservan dentro de 0,000002 mm; 104 rayos cambian en la salida exterior, 71 mantienen cruces adicionales heredados.

Alcance: exclusivamente la cara central; NO se han reconstruido los seis chaflanes, placas, ranuras, perímetro ni apoyos. No se certifican autointersecciones globales ni imprimibilidad. No se ejecutó Blender ni Bambu Studio. No imprimir producción. La comparación PNG muestra la malla real con iluminación por cara y su topología local.
