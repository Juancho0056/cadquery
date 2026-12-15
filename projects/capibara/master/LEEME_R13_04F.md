# R13.04G — ocho piezas independientes, sin duplicado dorado/morado

Ejecutar setup_master.py. Las dos uniones doradas son las mallas R13.04B montadas en su posicion magnetica original. Ya no se crea una copia dorada en el banco; las otras seis piezas quedan independientes a los lados. Se conservan referencias ocultas del historial.

Placa: 2 hombreras originales sin nuevo asiento, 2 uniones doradas (6,2 x 2,85 mm), 2 antebrazos y 2 manos (6,2 x 2,95 mm). Imanes 6 x 2,7 mm. Las conexiones entre hombrera/union/antebrazo y de accesorios siguen pendientes. No se ha validado el montaje completo ni el laminado. No se han cambiado las mallas. Pintura de soportes segun normales de caras, revisar laminado. Asignar filamentos manualmente por nombre en Bambu Studio.

---
Historial F:
# R13.04F — Muñecas magnéticas modulares

Base: maestro R13.04E. Ejecutar setup_master.py. El cuerpo y las piezas del torso no se modifican. Se mantienen los brazales R13.04B montados como referencia magnética, y los originales 04E en colección oculta.

En R13_04F_BRAZOS_MODULARES_AJUSTAR_POSES hay 8 objetos editables independientes, cuatro por lado. La mano y el antebrazo se muestran unidos en el banco, con holgura axial nominal 0,15 mm, mientras la unión dorada y la hombrera se muestran arriba en vista explotada. Las poses sobre el cuerpo son provisionales. No hay un .blend con las poses exactas realizadas por el usuario.

- P06_07/08: manos originales reorientadas, extensión de muñeca 2,5 mm y alojamiento nominal Ø6,2 x 2,95 mm. Llave antigiro integrada de 2,2 x 3,8 mm y altura 1,15 mm.
- P06_03/04: antebrazos candidatos, extensión local de 3,5 mm en la cara de unión para evitar perforar la carcasa delgada; bolsillo nominal Ø6,2 x 2,95 mm; llave receptora 2,7 x 4,3 mm, profundidad 1,45 mm.
- P06_05/06: copia de los brazales magnéticos 04B intactos, color dorado, en banco; los originales 04B permanecen en su posición sobre el cuerpo.
- P06_01/02: hombreras originales al 100 %, independientes y sin perforar.
- P04_01–14: originales en colección de referencia oculta; activar para estudiar las conexiones. No se han añadido imanes ni se han alterado sus geometrías. No se ha confirmado el mecanismo original de fijación.

Las cuatro mallas nuevas están cerradas, una componente cada una. Se ha usado remallado de 0,12 mm, de modo que puede haber variaciones locales de superficie. Se comprobaron 207 rayos por cavidad en un disco de radio 2,85 mm, fondo nominal a 2,95 mm. No se ha certificado el ajuste físico, el espesor mínimo global, el encaje con el cuerpo, la fuerza magnética ni la ausencia de colisiones en el montaje total. El espaldar del maestro sigue siendo la referencia anterior. No se ha ejecutado Blender ni Bambu Studio.

El 3MF contiene solo dos manos y dos antebrazos de prueba, cavidades hacia arriba. Laminar y revisar antes de imprimir. No imprimir el brazo completo hasta confirmar las poses y conexiones. Para compartir poses guardar .blend o ejecutar exportar_poses_R13_04F.py.
