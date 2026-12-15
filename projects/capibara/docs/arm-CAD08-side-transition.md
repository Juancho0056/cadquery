# CAD08 — transición lateral de muñeca sobre el conjunto

Las capturas del montaje CAD07 muestran un escalón horizontal en la pieza roja. Se probaron tres perfiles inferiores del panel lateral. Se selecciona z=30,8 mm y desplazamiento transversal -3 mm, en lugar de z=34,7 y -1,8 mm. Se mantiene la sección alta y pendiente aprobada, de modo que la transición inferior pasa de 3 a 6,9 mm de altura. El contorno máximo no cambia. La unión dorada CAD07 queda intacta. No se modifica el hueco frontal ni se reconstruye todavía la hombrera.

Ensayo local equivalente: sólido único válido, STL cerrado de 4.580 triángulos, cero intersección exacta con CAD07 y separación mínima 0,2 mm. Cero solapes de muñeca con cuerpo superior, mano, hombrera y guante en la cuadrícula de 0,2 mm. 512 primeras intersecciones de dos asientos, base y pestaña sin cambios respecto a CAD05. No certifica toda la holgura, la trayectoria de montaje ni el espesor mínimo. Las vistas VTK muestran reducción del escalón, no eliminación total de las transiciones.

## Abrir
Desde el clon actualizado: `git pull --ff-only`; `py projects/capibara/tools/build_arm_CAD08.py`. Blender > Scripting > `projects/capibara/tools/preview_arm_CAD08.py` > Alt+P. Se conserva el cuerpo y las cinco vistas de CAD07 y se añaden dos laterales de las piezas aisladas. El constructor mantiene los controles de CAD07 y añade 512 rayos de muñeca. No se requieren nuevas dependencias. El CLI portable y Blender no se han ejecutado aquí. Revisión visual, no impresión. No modificar originales ni guardar binarios en Library/Space.
