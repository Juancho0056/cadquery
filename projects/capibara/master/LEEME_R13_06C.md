# R13.06C — Auditoría del maestro, sin modificar geometrías

Abrir `setup_master.py` desde Blender en una escena nueva. Ejecutar y guardar .blend. Se mantienen todos los objetos y posiciones de R13.06B. El espaldar gris de la vista offline es R12C20B, no R13.03A. No exportar el maestro como pieza imprimible.

- `R13_06C_Ensamblaje.png`: vista ortográfica calculada a partir de las mallas estáticas, sin base ni booleanas dinámicas, colores ilustrativos. No es captura de Blender.
- `R13_06C_Auditoria.json`: nueva comprobación de 569 rayos por disco para pechera y brazos, comparación con fondos originales del cuerpo. En pechera los imanes se montan desde dentro; en brazos desde fuera. Separaciones nominales calculadas 2,20 y 2,285–2,30 mm. No prueba fuerza, polaridad ni trayectorias de montaje.
- Pieza amarilla: la cavidad histórica está deformada. La comparación del eje del cuerpo con la cara hipotética de la pieza indica desplazamiento lateral; no autorizar corte ni desplazar el imán del cuerpo. La proyección Y de la pieza amarilla y la correa no presenta intervalos válidos comunes en la cuadrícula usada (3 rayos descartados por paridad impar); no certifica ausencia de colisión. La distancia entre pares de vértices más próximos es una cota superior, no la distancia mínima de superficies.
- Activar `R13_06C_GUIAS_IMANES_NO_IMPRIMIR` para inspeccionar discos nominales y ejes del cuerpo, pechera, brazos y punto inferior trasero. Los círculos representan geometría de referencia y no son imprimibles. Los dos alojamientos del espaldar definitivo siguen sin verificar por falta de archivo.

No hay nuevo 3MF: esta revisión no cambia geometrías. Blender no disponible en el entorno de cálculo. No certificación física ni de colisión tridimensional global.
