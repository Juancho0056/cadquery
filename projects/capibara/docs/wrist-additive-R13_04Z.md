# R13.04Z: muñeca, reconstrucción aditiva

La revisión visual de Y muestra marca circular residual, transición marcada junto al imán y ondulaciones en el resto de la pieza. Z parte de S, no de Y: conserva los vértices del maestro y genera dos sólidos superpuestos para una unión booleana Exact en Blender. El panel exterior tiene una superficie objetivo plana inclinada y transición suave hasta quedar enterrada en el material original; la segunda adición nivela únicamente la depresión interna. No se desplaza la cara de acople ni se aplica un Solidify global.

Se probaron los dos operandos con NumPy/VTK/trimesh: cerrados, orientación coherente, bases y perímetros muestreados dentro del original, y sin distancias firmadas negativas en vértices y centroides frente a cinco vecinos por lado. Sobresalientes máximos muestreados 2,045 mm exterior y 1,603 mm interior. No son espesores mínimos ni una certificación de ausencia de colisiones. La unión y el render final requieren Blender.

## Abrir
Actualice la rama feature/capibara-blender-master y ejecute git lfs pull. Abra projects/capibara/tools/preview_wrist_R13_04Z.py desde Scripting y Alt+P. El script genera las dos uniones, verifica malla cerrada, componente única, orientación y primeras intersecciones de rayos de los asientos. Si falla, detiene la creación de comparaciones y conserva la escena anterior. Si pasa, crea seis escenas comparativas independientes: exterior, interior y lateral de cada lado. F12 para render; desactivar Overlays para inspección limpia. No se reemplaza el maestro ni se exporta impresión.

Los bordes irregulares y estrías fuera de las dos zonas siguen pendientes. No se ha ejecutado Blender en el entorno de desarrollo. No guardar en Library o Space.
