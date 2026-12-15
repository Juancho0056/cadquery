# CAD16 — carcasa posterior inicial

Se conserva CAD15 y ambos brazos. Nueva carcasa posterior CAD de 13 secciones medidas sobre el cuerpo y envolvente del original, de 60 × 49 mm en X/Z. Dos alojamientos de 6,2 × 2,95 mm en los ejes de R12C19G; boca a 2,05 mm del fondo de referencia corporal. El tercer imán posterior pertenece a la pieza amarilla inferior, no al espaldar. Los ocho puntos superiores de accesorios se registran en el informe como referencia; sus encastres todavía no se han construido. No se reutilizan triángulos originales en la construcción.

Ensayo local: sólido único válido, 244 caras CAD, STL cerrado de 5.600 triángulos. 320 rayos de fondos/coronas correctos. Rejilla 0,25 mm sin puntos compartidos con cuerpo superior, pechera, ocho piezas de brazos y cinturón original. No certifica colisión continua, trayectoria de montaje, espesor mínimo ni resistencia. El CLI comprueba también las otras piezas del cuerpo. Pendiente acabado estético y conexiones superiores. No imprimir todavía.

## Visualizar
`git pull --ff-only`; `py projects/capibara/tools/build_torso_CAD16.py`. Requiere CAD15 ya generado y maestro hidratado. Abrir `projects/capibara/tools/preview_torso_CAD16.py` en Blender y Alt+P. Escenas Cuerpo_posterior, Espaldar_exterior, Espaldar_interior, Espaldar_original y Torso_tres_cuartos. Se conserva el frente CAD15 y los ocho brazos; solo se generan STEP/STL/NPZ del espaldar en generated/CAD16. El modelo equivalente y las pruebas se ejecutaron localmente; CLI publicado y Blender pendientes. No guardar binarios en Library/Space.
