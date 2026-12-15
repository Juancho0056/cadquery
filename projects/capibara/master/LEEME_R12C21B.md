# R12C.21B — Pechera, contrapartes magnéticas delgadas

Maestro completo editable, experimental; NO imprimir todavía. R12C21A intacta.

1. Extraer ZIP en una carpeta nueva y ejecutar únicamente `setup_master.py` desde Blender.
2. Seleccionar `P03_01` (pechera); ocultar el cuerpo para inspeccionar las dos cavidades nuevas. La Shape Key de curvatura 20A permanece intacta.
3. En Text Editor abrir `R12C21B_Validacion_Blender.json`. `PASS_PRELIMINARY` significa que se comprobaron ambos fondos, topología, reserva axial y piel exterior local. `FAILED_ROLLBACK` significa que se retiraron las dos parejas de booleanas y se conserva la pechera anterior. No exportar herramientas.
4. `ENABLE_R12C21B_CHEST_SEATS = False` permite recuperar el diseño 21A; `SHOW_MAGNET_GUIDES = True` activa las guías. Mantener controles de cuerpo y curvatura en sus valores de referencia durante la inspección; al modificarlos hay que volver a comprobar las interfaces.

## Decisión experimental
Imán del cuerpo 6 x 2,7 mm intacto. Contraparte candidata en pechera 6 x 1 mm, NO equivale a las probetas anteriores. Diámetro de cavidad 6,2 mm, profundidad 1,15 mm, diámetro exterior 9,4 mm, chaflán 0,3 mm; separación nominal seca 2,2 mm. No se amplía la piel exterior. Se requiere verificar físicamente la fuerza y adhesión, con probetas de la misma combinación y polaridad. Una contraparte de acero podría evaluarse por separado. No instalar discos pequeños accesibles en juguetes; asegurar contra desprendimiento.

## Comprobación
9.228 rayos refinados de huella; holgura axial mínima 0,322 mm; reserva axial continua mínima tras el fondo 1,508 mm / 1,558 mm. Sin intersecciones detectadas por rayos de la herramienta con casco, máscara, correa o protecciones de brazos. No es una prueba continua de colisiones, espesor normal global, resistencia, trayectoria de montaje o fuerza. Las cavidades antiguas no se eliminan expresamente en esta versión. No se ha ejecutado Blender en el entorno de generación. Scripts comprobados sintácticamente. Las booleanas se evalúan al cargar Blender y tienen reversión conjunta si falla cualquiera de los dos alojamientos.
