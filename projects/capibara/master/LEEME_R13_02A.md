# R13.02A — Recuperación fiel de la pechera P03_01

Extraer el ZIP completo y ejecutar solamente `setup_master.py` en Blender. `ENABLE_R13_02A = False` recupera H. No hay operaciones booleanas de pechera al cargar esta revisión.

## Cambios
- Se reutiliza la malla exterior original P03_01; no se redibujan los paneles, el hexágono ni los escalones. Traslación rígida Y=-0,70 mm y Z=-1,00 mm, sin escala ni rotación.
- Se reconstruyen dos cavidades locales, nominalmente Ø6,20 x 2,85 mm, para los imanes existentes Ø6 x 2,7 mm. Fondos a la cota prevista; separación nominal 2,20 mm. El exterior original se conserva en las proyecciones comparadas.
- Se descarta la deformación extensa del interior por introducir rugosidades. Las transiciones alrededor de los alojamientos requieren refinamiento.
- No se recorta la base original para obtener apoyo plano. Se evaluará orientación, brim/apoyo removible.
- No se modifica el resto de la armadura. Las referencias original en misma pose, H y R12C20A están ocultas en el Outliner.

## Validación y límites
Malla indexada cerrada y orientada, un componente conexo; 0 penetraciones axiales del cuerpo y 0 solapes proyectados con casco, máscara, brazos o correa. La holgura mediana axial es 1,97 mm (no distancia normal). Los 71 rayos con cruces adicionales detrás de los fondos magnéticos reproducen cruces de la geometría original; no se certifica espesor mínimo global ni autointersecciones. La importación de la malla original en CGAL falló, por lo que los asientos se construyeron mediante sustitución local de parches. No se ejecutó Blender ni Bambu Studio; no es una versión liberada para impresión. La topología original puede conservar defectos de fabricación. Prioridad: recuperación estética y validación en Blender.

Los scripts offline de construcción son históricos/candidatos, no son necesarios para cargar el maestro. Los NPZ finales son la fuente exacta de la versión.
