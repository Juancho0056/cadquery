# R13.02D-V1 — Validación funcional, sin cambio de geometría

El maestro D se conserva íntegro. Ejecutar `setup_master.py` como antes. Para revisar las dos orientaciones de impresión, abrir y ejecutar `setup_print_review.py` desde el editor de texto de Blender. Crea dos escenas nuevas independientes (−20° y +35° sobre X), con una sola pechera en cada escena, colocada en Z=0; no modifica el ensamblaje. Se pueden seleccionar desde el selector de escenas. Coordenadas en mm; escala de escena 0,001 m por unidad. Verificar tamaño al exportar/importar (ancho 61,99 mm); no se incluye STL/3MF. El archivo no ha sido ejecutado en Blender aquí.

## Resultados
- Malla D y todos los archivos originales sin modificación; hash de la pechera comprobado.
- Holgura axial en proyección Y (malla estática): 44.768 muestras, mínimo 0,379 mm, mediana 1,810 mm, p95 3,597 mm, sin penetraciones detectadas. No equivale a distancia normal ni a validación de trayectoria de montaje.
- Sin solapes proyectados en cinco vecinos (casco, máscara, correa, brazos). Las booleanas dinámicas de otras piezas no fueron evaluadas en Blender.
- Dos imanes nominales de 6 × 2,7 mm; 569 rayos por disco de 6 mm, 0 interferencias axiales detectadas antes del fondo. Reserva continua mínima por primera salida: 1,318/1,304 mm. 47/24 rayos con cruces adicionales después del fondo; no constituyen por sí mismos prueba de autointersección. No se autoriza fabricación definitiva.
- 55 orientaciones X evaluadas en pasos de 5°. Área de caras descendentes con normal más allá de 45° respecto de la horizontal de referencia (n·Z < −cos45°), no área real de soportes. Huella: unión de proyecciones de triángulos recortados a Z≤0,2 mm; no área de extrusión de primera capa.
- Candidata A −20°: 37,71 mm² de huella próxima a placa, 345,09 mm² descendentes. Candidata B +35°: 5,33 mm² y 102,63 mm². Evaluar A primero por estabilidad; B con brim y soportes si el laminado lo requiere. No cortar el contorno original.

## Siguiente prueba
En Bambu Studio, usar el perfil PETG habitual de la A1. Como punto de partida con boquilla 0,4 mm: capa 0,16 mm, 4 perímetros, brim externo 5–8 mm si necesario; revisar visualmente las primeras capas y los fondos magnéticos. No imponer valores de temperatura o flujo distintos al perfil ya probado. Inspeccionar soportes y puntos de contacto, especialmente interior y relieves. Realizar una sola prueba piloto antes de fabricar la armadura completa. Comprobar inserción, polaridad, asentamiento, separación real y sujeción. No hay certificación de laminado, espesor 3D o autointersecciones.

`validate_R13_02D.py` reproduce el análisis offline (NumPy, SciPy, trimesh, numba, shapely, scikit-image y matplotlib). No ejecutar este script dentro de Blender. `R13_02D_Validacion.json` contiene resultados; PNG muestra holgura y distribución de rayos.
