# CAD03 — recuperar la pendiente lateral

Las capturas CAD02 muestran un escalón vertical entre el frente y la parte posterior, frente a la pendiente original. CAD03 conserva la geometría funcional CAD02 y fusiona dos paneles CAD nuevos, con loft reglado, base inclinada de integración y corte superior de pendiente -0,6 mm/mm. Se emplean perfiles asimétricos para dejar espacio a la unión dorada, con 1,9 mm de separación en Y (no espesor normal mínimo certificado). No se reutilizan triángulos. La anchura aumenta de 22,85 a 27,80 mm; es un cambio deliberado para recuperar cobertura sin invadir la unión, sujeto a revisión visual. Quedan transiciones inferiores visibles y falta el chaflán fino.

Ensayo local equivalente: sólido válido único, 152 caras CAD, STL cerrado de 3.596 triángulos. Cero puntos ocupados compartidos con cinco vecinos izquierdos en cuadrículas de 0,35 y 0,25 mm. Los 128 rayos por asiento mantienen los resultados CAD02; diferencia máxima inferior de 0,379 mm permanece. No es una certificación de colisión continua, espesores o ajuste.

## Revisar
Desde la raíz del clon: `git pull --ff-only` y `py projects/capibara/tools/build_wrist_CAD03.py`. Abrir en Blender `projects/capibara/tools/preview_wrist_CAD03.py`, Alt+P. Se generan seis cámaras, con referencia original S a la izquierda y CAD03 a la derecha; empieza por el lateral positivo. No requiere librerías nuevas. CAD02 queda intacta. El script portable empaqueta la construcción local probada; Blender no ejecutado aquí. No imprimir todavía.
