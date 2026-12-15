# R13.06B — Maestro de ensamblaje provisional

Descomprimir todo en una carpeta nueva. Abrir Blender con una escena nueva, en el editor de texto abrir `setup_master.py` y ejecutar Run Script. Guardar como .blend. Se conserva el maestro anterior en `setup_master_R13_02D_original.py`.

Incluye el cuerpo y la pechera R13.02D-V1 del respaldo, más brazos R13.04B, botas R13.05A y correa R13.06A en sus coordenadas originales de ensamblaje, sin modificar las mallas. Versiones reemplazadas quedan ocultas. Casco, mascara, base y pieza amarilla conservan las versiones del respaldo.

**Falta el espaldar R13.03A:** se conserva la referencia anterior R12C20B con sus herramientas booleanas experimentales de R12C19G; no es sustituto de la ultima pieza laminada. No certificar interferencias con ella. La pieza amarilla R12C20C conserva una cavidad deformada y no se autoriza imprimir.

Activar la colección `R13_06B_GUIAS_IMANES_NOMINALES_NO_IMPRIMIR` en el Outliner para ver círculos de referencia de cuerpo, cara del imán, boca y fondo en pechera y brazos. Son guías derivadas de los informes previos, no mediciones nuevas ni sólidos. Las guías antiguas quedan ocultas por defecto. No exportar guías ni inventario.

Validaciones realizadas: integridad del ZIP, sintaxis Python, hashes, dimensiones de arrays e índices de las cinco mallas. No se ejecutó Blender ni se comprobó el ensamblaje, interferencias, polaridad o retención en esta revisión. No imprimir el maestro. Los 3MF individuales anteriores se conservan sin cambios.
