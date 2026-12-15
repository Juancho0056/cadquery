# CAD01 — muñeca nueva, CAD paramétrico

Cambio de método: el original S se usa únicamente para medir la envolvente, las dos posiciones de imanes, el conector inferior y las holguras. CAD01 no importa ni reutiliza mallas anteriores. Construye perfiles poligonales, sólidos reglados, chaflanes de perfil, cilindros, conos y cortes booleanos en CadQuery/OCP. Los dos asientos magnéticos nominales mantienen 6,2 mm de diámetro y 2,95 mm de profundidad en los ejes documentados. El perfil del encastre inferior se aproxima con plano inclinado y pestaña; no es todavía una copia funcional exacta.

Ensayo local con CadQuery 2.8.0: segunda variante sólida válida, 99 caras CAD, STL cerrado de 3.322 triángulos (original 286.672). La primera variante producía solapes de rejilla con unión y guante; el recorte paramétrico y el ajuste del hueco rectangular de la segunda variante eliminan los solapes detectados en una rejilla de 0,35 mm del lado izquierdo. 128 rayos por alojamiento: diferencias máximas de fondos lateral y superior inferiores a 0,001 mm frente a S. Conector inferior: hasta 0,379 mm; pestaña: 0,144 mm. Pendiente de corregir y comprobar físicamente. El método no certifica el mínimo espesor de todas las paredes ni colisión continua. Los resultados corresponden al prototipo local; el CLI portable empaqueta la misma construcción. Blender no ejecutado aquí.

## Generar y revisar
Desde la raíz del repositorio actualizado:
```powershell
git pull --ff-only
py -c "import cadquery, trimesh; print(cadquery.__version__)"
# Si falta alguna dependencia:
# py -m pip install cadquery trimesh
py projects/capibara/tools/build_wrist_CAD01.py
```
Genera STEP, STL, NPZ y manifest en generated/CAD01. El directorio debe ser nuevo. Abrir Blender > Scripting > Open > projects/capibara/tools/preview_wrist_CAD01.py > Alt+P. Cuatro cámaras con la misma referencia S fija a la izquierda y CAD01 a la derecha. El original NPZ debe estar hidratado (git lfs pull). También se puede importar el STL local directamente; está en coordenadas de montaje, milímetros. No se requiere generar AA/AD.

No se sustituye el maestro, no se modela todavía el espejo derecho, no imprimir hasta aprobar ajuste y espesores. Los binarios se generan en el clon local; no se almacenan en ChatGPT Library o Space.
