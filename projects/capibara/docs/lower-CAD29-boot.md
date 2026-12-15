# CAD29 — placas doradas y primera bota

Cinturón CAD28: mismos vértices y caras; solo nuevas etiquetas de material para ampliar el dorado a tres placas frontales y conservar acentos anteriores. Ensayo local: área dorada 199,25 → 340,08 mm²; clasificación por polígonos proyectados y normales exteriores, no segmentación exacta de todos los relieves. La amarilla CAD28 se copia por hash. Torso intacto.

Bota izquierda: reconstrucción paramétrica con siete secciones exteriores octogonales, cavidad abierta derivada de las dimensiones del pie original, dos ranuras transversales y placa de empeine elevada. Conserva la cota de suela original aproximadamente -14,55 mm; reduce altura del collar para dejar espacio al cinturón. Sólido válido, STL cerrado de 276 triángulos, volumen 14.364,78 mm³, dimensiones 28,5 × 43,3 × 20,05 mm. Muestreo local 0,25 mm sin solapes con Foot_L o cinturón; otros vecinos revisados por cajas disjuntas. Bota derecha original como referencia, no nueva. No se ha diseñado ni validado un encastre magnético o mecánico nuevo. Refuerzos de imanes inferiores y amarilla pendientes. No aprobado para impresión.

## Visualizar
`git pull --ff-only`; `py projects/capibara/tools/build_lower_assembly_CAD29.py`. Requiere CAD28, CAD25, CAD22 y CAD14 generados y maestro hidratado. Abrir `projects/capibara/tools/preview_torso_CAD29.py` en Blender y Alt+P. Escenas Botas_comparacion, Bota_L_aislada, Bota_L_interior, Bota_L_original y Bota_L_acople; Aletas_montadas sigue como vista inicial. El CLI completo y Blender no se han ejecutado aquí. No Library/Space.
