# R12C.19E — montaje rígido recuperado
Ejecutar únicamente setup_master.py en escena nueva. Guardar como .blend.
Se recuperaron las cuatro poses del STL Untitled.stl mediante correspondencia geométrica rígida. La pechera y correa se mantienen exactamente; espalda y pieza pequeña se centran en X y se elimina la inclinación lateral conservando la orientación del usuario. La separación en Z se evalúa únicamente en una franja central proyectada. No se ajustan dimensiones, curvaturas ni imanes.
Para reproducir exactamente el STL del usuario cambiar USE_EXACT_USER_POSES = True en setup_master.py antes de ejecutarlo. Las poses originales y las candidatas se incluyen en R12C19E_Poses.json. No se importa el cubo de escena.
13 piezas corporales y 56 componentes originales conservados. Los 52 componentes todavía no posicionados permanecen ocultos. No imprimir. Blender no ejecutado en este entorno.
