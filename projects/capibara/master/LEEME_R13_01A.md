# R13.01A — Pechera: ajuste de hombros y espesor

Abrir escena nueva en Blender y ejecutar únicamente `setup_master.py`. Guardar como .blend. No es una versión liberada para impresión.

- `Armor_Chest_R13_01A`: carcasa reconstruida, editable. Se recortó simétricamente el borde superior en hombros y aumentó localmente la reserva de material. Se conserva el cuerpo, la posición, los relieves y los imanes de 6 × 2,7 mm.
- `ENABLE_R13_01A=False` recupera R13.01; `ENABLE_R13_01=False` recupera 21B.
- Los alojamientos se construyen por booleanas al cargar; consultar `R13_01A_Validacion_Blender.json` en Text Editor. Si falla cualquiera, ambos se retiran. No imprimir si hay fallo.
- Primera orientación candidata: vertical (Z del ensamblaje hacia arriba), con el borde inferior hacia la placa. Comparar en Bambu Studio con alternativas y revisar los alojamientos inclinados y soportes; no se ha laminado.
- Evaluación por proyección a 0,2 mm y rayos paralelos de huella magnética. No certifica espesor mínimo global, colisiones continuas, autointersecciones ni trayectoria de montaje.
- La base de exhibición se mantiene sin cambios; se trabajará al final.
