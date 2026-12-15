# CAD25 — aletas bicolor y espaldar refinado

Se mantienen los brazos CAD14 y la pechera CAD22 por hash, los centros de los tres anclajes, las lengüetas de 8,5 × 10,5 mm, las guías de 9 × 11 mm y los alojamientos de diámetro 6,2 mm × 2,95 mm. Las tapas conservan el constructor CAD24. Las alturas totales de las aletas laterales (34 mm) y central (25 mm) permanecen intactas. Se reemplazan las bases rectangulares por perfiles trapezoidales biselados y se fusiona un panel de relieve nominal 0,45 mm en cada aleta, manteniendo los cinco detalles circulares. Carcasa roja, relieve dorado, índices de material para visualización/pintura, no piezas adicionales. Se conserva la anchura central para no alterar silueta/acople. Se incrementa 0,6 mm la proyección nominal de la columna dorsal y se suaviza la transición de los collares con un recorte angular mayor (2,2 → 3 mm).

Ensayo local equivalente: cuatro sólidos nuevos válidos, mallas cerradas y orientadas, seis pares sin intersección, separación mínima espaldar/aleta 0,15 mm; nueve extracciones muestreadas sin solapes con espaldar a +1/+3/+8 mm. Tres tapas válidas con separación de 0,25 mm respecto al espaldar y seis pares mixtos compatibles sin intersección. Ocho grupos magnéticos (1.280 rayos), ocho ranuras y cinco rebajes circulares comprobados. Los paneles de las tres aletas tienen caras rojas y doradas, con área dorada de 125,35/58,65/125,42 mm². Rejilla estática 0,25 mm contra las 13 piezas del cuerpo original para espaldar, aletas y pechera existente: cero solapes detectados. Espaldar 17.487 puntos a menos de 1 mm del cuerpo; distancia mínima entre muestras 0,354 mm. No equivale a certificación física. Falta ejecutar el CLI completo y Blender, comprobar los restantes pares de brazos/cinturón/tapas, espesores y retención física. No aprobado para imprimir.

## Visualizar
```powershell
git pull --ff-only
py projects/capibara/tools/build_torso_CAD25.py
```
Requiere CAD22 y CAD14 generados y maestro hidratado. Abrir `projects/capibara/tools/preview_torso_CAD25.py` en Blender y Alt+P. Escenas Aletas_montadas, Aletas_frontal, Aletas_perfil, Aletas_oblicua, Aletas_aisladas, Cuerpo_posterior (con tapas). El código genera los STEP/STL/NPZ localmente; no se sobrescriben revisiones ni se guardan binarios en Library/Space.
