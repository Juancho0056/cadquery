# R13.04Y — comparación de muñeca, sin reemplazar el maestro

A partir del maestro R13.04S (no de los refuerzos generales U/V), se crea una variante separada para revisar exclusivamente las dos marcas indicadas por el usuario. Ambas depresiones se localizaron en renderizados VTK del NPZ real: panel lateral sobre el asiento y fondo superior interno. No eran perforaciones abiertas de la malla. Se nivela el panel hacia afuera, con transición alrededor del collar, y se rellena la depresión interna hasta el plano inclinado del borde próximo. La cara de acople restante no se desplaza. No es un nuevo componente de impresión adicional: es un reemplazo experimental de la pieza original completa.

## Abrir la comparación
1. Desde el repositorio, ejecutar `git pull --ff-only` y `git lfs pull` en feature/capibara-blender-master.
2. En Blender, Scripting > Open, abrir `projects/capibara/tools/preview_wrist_R13_04Y.py`.
3. Run Script (Alt+P). Seleccionar Layout y pulsar F12 para renderizar.
4. El selector de escenas permite elegir R13_04Y_L_Exterior, R13_04Y_L_Interior, R13_04Y_R_Exterior, R13_04Y_R_Interior. Cada escena tiene original y candidato lado a lado, cámara y luces. Las escenas son independientes del maestro anterior.
5. Guardar una copia .blend local si se desea. No sustituir el maestro.

La fórmula solo requiere NumPy; verifica SHA-256 de los dos NPZ hidratados. La rama ya contiene punteros LFS de las dos geometrías. Se ejecutó localmente la fórmula y se generaron renderizados VTK reales de las mallas. El código de escena Blender no se ha ejecutado aquí (Blender no disponible).

## Medidas
- Centro de la marca exterior: +1,819 mm hacia afuera, superficie opuesta sin cambios en la sección muestreada.
- Panel exterior adyacente: +0,617 mm hacia afuera.
- Centro de la marca interna: relleno +1,539 mm hasta borde ajustado; cara inferior intacta en la sección.
- Se conservan 286.672 triángulos, 143.320 vértices, winding y aristas cerradas. No hay nuevos pares detectados de intersección no adyacente entre caras afectadas ni colisiones triangulares con las cuatro mallas vecinas examinadas por lado.
- 324 caras presentan rotación de normal de al menos 90 grados en la transición de los huecos. Esto no equivale automáticamente a inversión de winding; requiere revisión de acabado. No se certifican caras adyacentes ni todos los contactos del conjunto. Se conserva el alojamiento real; el borde exterior del collar más allá de radio 4,55 mm se mezcla con el panel.
- Persiste una huella de contorno leve en la vista local: candidato de revisión visual, no aprobado para impresión.

No se altera ni elimina ninguna geometría fuente; el candidato se genera directamente en Blender desde el maestro versionado. No se almacena en ChatGPT Library ni Space.
