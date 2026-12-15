# CAD04 — unión dorada del brazo izquierdo

Se conserva CAD03, incluidos sus paneles y alojamientos. La unión dorada es un nuevo sólido paramétrico independiente que conecta la muñeca al asiento superior de la hombrera. Perfiles poligonales reglados, recorte interior elíptico y dos cilindros; no reutiliza mallas. Los ejes registrados en R13_04J_new_seats.json se mantienen: inferior (-44,5; -7,5; 38,7), normal -Z; superior (-37; -3,5; 60,5), normal +Z. Diámetro nominal 6,2 mm, profundidad 2,95 mm. El asiento superior de CAD03 está a z=38,5; separación nominal 0,2 mm. La boca interna de la hombrera R13.04R está a z=62,3, separación nominal 1,8 mm respecto a la unión. No modificar estos centros sin revisar todo el ensamblaje.

El ensayo local genera un sólido válido de 92 caras CAD y STL cerrado de 3.306 triángulos (original 216.892). La intersección booleana exacta entre ambos sólidos CAD es 0 mm³ y la distancia mínima es 0,2 mm. En la cuadrícula común de 0,2 mm no se detectaron puntos ocupados compartidos con cuerpo superior, CAD03 ni hombrera original izquierda tras ajustar la esquina superior. 128 rayos por asiento de unión: diferencias de fondo respecto a la unión original inferiores a 0,0001 mm. Se comprobaron 960 puntos por asiento en el sólido, incluyendo cavidad libre y material hasta 4,15 mm de profundidad. No certifica todo el espesor ni ajuste físico.

## Revisar
Desde la raíz del clon actualizado:
```powershell
git pull --ff-only
py projects/capibara/tools/build_arm_union_CAD04.py
```
Abrir en Blender Scripting `projects/capibara/tools/preview_arm_CAD04.py`, Alt+P. Genera los dos componentes en generated/CAD04, STEP/STL/NPZ independientes, sin modificar CAD03. Cuatro cámaras comparativas con referencia S a la izquierda y CAD03+CAD04 a la derecha. CAD04_Ensamble muestra solo las dos piezas nuevas, en su posición relativa real. La comparación necesita los dos NPZ originales hidratados. No instalar nuevas dependencias si CadQuery y trimesh ya funcionan.

Se mantienen los archivos y modelos anteriores. El borde frontal se deja intacto para evaluar la separación con la unión antes de subirlo. Pendientes: ajustes estéticos, encastre inferior de muñeca, espesor mínimo, espejo derecho, siguiente hombrera y pruebas físicas. No imprimir. Se ejecutó la construcción local equivalente y render VTK; el CLI publicado y Blender no se han ejecutado aquí. Sin persistencia en Library/Space.