# R12C.19D — Ensamblaje rígido provisional del torso

1. Extraer el ZIP completo en una carpeta nueva.
2. Abrir una escena nueva en Blender. Abrir `setup_master.py` desde el editor de texto y ejecutar Alt+P. Guardar como .blend.
3. Inspeccionar las vistas frontal (Numpad 1), posterior (Ctrl+Numpad 1) y lateral (Numpad 3).
4. La colección `Armadura_01_Torso_POSICION_PROVISIONAL` contiene cuatro objetos independientes. `Armadura_original_INVENTARIO` conserva los demás objetos de armadura y está oculta; activar su monitor en Outliner si se necesita. Base y cuerpo original en una colección de referencia oculta.

Se conservan las mallas originales de R12C19C1 y las 13 piezas del cuerpo R12C18. Los cuatro objetos posicionados usan únicamente transformaciones rígidas (det R = 1); no hay modificaciones de vértices ni escalados. Colores dorado y morado son de inspección, no una asignación de colores originales certificada.

## Limitaciones
- P05_04 es candidata a la pieza pequeña trasera; confirmar visualmente identidad, orientación y altura.
- Correa: búsqueda de 336 poses con muestreo de 18.000 puntos de superficie y distancia aproximada a envolvente del cuerpo de 0,5 mm. Pose seleccionada: 28,42% de muestras dentro de la envolvente por más de 0,5 mm. No es una medición de volumen de penetración, y puede incluir las pestañas internas. No es ajuste aceptado.
- Pechera: pose rígida anterior, no comprobada contra la correa.
- Espalda: elevada 12,5 mm respecto a pose previa para liberar la correa; Y reajustada por proyección axial. Holgura axial central mediana de aproximadamente 4,82 mm; no es ajuste definitivo.
- Se conserva todo el inventario original. No se posicionaron las demás piezas todavía.
- Sin pruebas de Blender, interferencias exactas, fabricación ni fuerza magnética. NO imprimir.
