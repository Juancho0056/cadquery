# R12C.19F — Maestro Blender, pieza amarilla trasera

- Abrir una escena nueva y ejecutar solo `setup_master.py`. Guardar como .blend.
- Por defecto P05_04 se desplaza +0,85 mm en Y, manteniendo X, Z, orientación y escala. El resto del ensamblaje y las 13 mallas corporales permanecen intactos.
- `USE_R12C19E_POSES = True` recupera la pose previa; `USE_EXACT_USER_POSES = True` recupera Untitled.stl.
- Colección `R12C19F_GUIAS_MAGNETICAS_NO_IMPRIMIR`: activar monitor en Outliner o `SHOW_MAGNET_GUIDES = True` antes de ejecutar. Guías de los planos de los tres imanes traseros y objetivo provisional de la pieza amarilla. No exportar.
- Asignación confirmada por el usuario: back_L y back_R sujetan P03_02 (espalda morada); back_lower sujeta P05_04 (amarilla).
- El alojamiento circular original de P05_04 tiene diámetro de fondo ajustado 4,61 mm. No acepta el imán de 6 mm sin rediseño. Se conserva por ahora.
- No perforar ni imprimir. El plano objetivo a 2,4 mm no tiene una cubierta corporal de 1,2 mm garantizada; se debe diseñar el sistema funcional y validar la contraparte.
- El informe contiene resultados de muestreo y limitaciones. No se ejecutó Blender.
