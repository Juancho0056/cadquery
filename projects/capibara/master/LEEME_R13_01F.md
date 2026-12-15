# R13.01F — Variante de apoyo para la pechera

Extraer todo en una carpeta nueva, abrir Blender y ejecutar setup_master.py. Guardar como .blend. Para volver a E, ENABLE_R13_01F = False.

La malla F deriva de E mediante una corrección radial suave y recorte planar inferior. La reconstrucción de sólidos independientes no terminó dentro del límite de ejecución y se descartó. La forma superior y lateral no se rediseñó completamente. Las fuentes editables E se conservan como referencia, no se sincronizan con F.

Plano inferior: 127.09 mm², recorte 0.75 mm en la dirección de impresión, inclinación candidata -15° según normal de placa (0,-0.258819,0.965926) en coordenadas de ensamblaje. Para orientar una copia sin modificar el maestro, rotar -15° alrededor de X en coordenadas de ensamblaje y trasladarla hasta Z=0. El grupo Plano_apoyo identifica la superficie. No es una validación de laminado; las superficies descendentes pronunciadas aún requieren evaluación.

Alojamientos de 6 x 2.7 mm, profundidad nominal 2.85 mm, reserva exterior muestreada 1.809/1.812 mm. No se modifica el cuerpo ni las otras piezas.

F conserva ondulaciones residuales y aumenta el volumen. No se certificó espesor global, autointersecciones o montaje físico. No se ejecutó Blender ni Bambu Studio. No imprimir producción.
