# R13.01B — Pechera con exterior independiente

Extraer todo en una carpeta nueva. Abrir Blender en escena nueva, ejecutar únicamente `setup_master.py` y guardar como .blend. No es una versión liberada para imprimir.

- `Armor_Chest_R13_01B`: sólido editable integrado; interior R13.01A conservado mediante subdivisión lineal, exterior B-spline simétrico y relieves poligonales con chaflán proyectado de 0,65 mm. La superficie exterior ya no copia el relieve abdominal del cuerpo.
- Grupos de vértices: Interior_Ajuste_cuerpo, Exterior_Carcasa, Hexagono_central, Panel_izquierdo, Panel_derecho, Placa_inferior, Banda_intermedia. Son ayudas de edición, no sólidos independientes. Los parámetros de la superficie y los paneles están en `R13_01B_Exterior.json` y en Text Editor; modificar el JSON por sí solo no regenera la malla. `rebuild_R13_01B.py` permite reconstruirla fuera de Blender (requiere NumPy, SciPy, Shapely, Numba, trimesh, scikit-image; luego ejecutar `audit_R13_01B.py`).
- `ENABLE_R13_01B=False` recupera R13.01A. Los flags de versiones previas siguen disponibles.
- Imanes 6 x 2,7 mm; alojamiento 6,2 x 2,85 mm; separación nominal 2,20 mm. Consultar `R13_01B_Validacion_Blender.json` en Text Editor: si falla una booleana se retiran las dos. No imprimir con fallo.
- La comparación muestra mallas antes de booleanas. Las mediciones son aproximaciones por proyección y rayos. No se ejecutó Blender ni Bambu Studio; falta evaluar soportes, espesores globales y montaje físico. La orientación vertical sigue siendo candidata, no validada.
- Se mantiene la base y el resto del conjunto sin modificaciones. El aumento de volumen antes de booleanas es 2,5%; en un extremo local el desplazamiento en profundidad llega a 4,4 mm. Revisar proporciones y acabado en Blender.
