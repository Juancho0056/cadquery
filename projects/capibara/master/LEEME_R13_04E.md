# R13.04E — Maestro con brazos sueltos

Extraer todo el ZIP. Abrir setup_master.py en el editor de texto de Blender y ejecutar Run Script, igual que en revisiones anteriores. Guardar como un nuevo .blend.

- Los dos brazales magneticos R13.04B quedan montados en su posicion previa. Son referencias de acople, no son brazos completos.
- En R13_04E_BRAZOS_SUELTOS_MOVER_A_MANO se encuentran las 8 mallas originales de la placa 6, al 100% de escala y sin cortes, con pivotes individuales. Las columnas L/R se ubican fuera del cuerpo para que no se superpongan. Nombres de grupos son hipotesis, no identificacion definitiva. Los colores son solo de inspeccion.
- Seleccionar objeto en modo Object y mover G, rotar R, escalar S (si fuera necesario). No aplicar transformaciones ni fusionar. Mantener los brazales magneticos en posicion hasta resolver el montaje.
- La coleccion oculta R13_04D_Piezas_originales_posadas_NO_IMPRIMIR conserva las poses fallidas de referencia.
- La coleccion R13_06C_GUIAS_IMANES_NO_IMPRIMIR se puede mostrar para inspeccion.
- Guardar el .blend con los cambios y compartirlo; alternativamente ejecutar exportar_poses_R13_04E.py despues de guardar el .blend y compartir el JSON generado.

No imprimir esta revision. La espalda montada es todavia R12C20B de referencia, no la R13.03B impresa. No se ha ejecutado Blender en este entorno. Se han conservado los archivos originales y el cuerpo, y no se modificaron las mallas de las piezas ya impresas. Los brazos fusionados de versiones previas son historicos, no activos.
