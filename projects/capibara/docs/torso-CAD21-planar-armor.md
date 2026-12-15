# CAD21 — reconstrucción mecánica del espaldar

La referencia aprobada por el usuario es el render posterior de la armadura, no la pechera con reactor. CAD19 y los ocho componentes de brazos permanecen intactos. No se usa el sólido exterior de CAD20: solo sus secciones interiores medidas, referencias magnéticas y funciones primitivas. CAD21 construye un sustrato axial nominal de 2,6 mm y diez placas independientes durante el modelado, con caras planas ajustadas, biseles propios, yugo superior, columna, alas, flancos y cierre lumbar, unidas por booleanas en un solo sólido. Ocho ranuras son rebajes reales; acentos dorados son etiquetas de material, no piezas separadas. Se ajustó el cierre lumbar para no ocultar las ranuras inferiores.

Ensayo local equivalente: 526 caras CAD, volumen 12.030,95 mm³, STL cerrado de 5.196 triángulos; ocho mediciones de profundidad de ranuras (cuatro de 0,85 mm y cuatro de 0,75 mm). Los dos asientos mantienen diámetro 6,2 mm y profundidad 2,95 mm; 320 rayos de fondos y coronas correctos. Cero puntos compartidos en cuadrícula de 0,25 mm con cuerpo superior, ocho piezas de brazos, pechera CAD19 y cinturón original. No equivale a certificación de colisión continua, espesor mínimo ni prueba física. Encastres de accesorios pendientes. La geometría es una interpretación paramétrica del render y requiere revisión visual. No aprobado para imprimir.

## Abrir en Blender
Desde el clon actualizado:
```powershell
git pull --ff-only
py projects/capibara/tools/build_torso_CAD21.py
```
Reutiliza generated/CAD19, CAD14 y los originales hidratados. Abrir `projects/capibara/tools/preview_torso_CAD21.py` en Blender y ejecutar Alt+P. Abre Cuerpo_posterior por defecto; Espaldar_exterior, Espaldar_interior y Espaldar_oblicuo permiten inspección. El constructor produce STEP/STL/NPZ del espaldar en generated/CAD21. El CLI publicado y Blender no se ejecutaron aquí; los ensayos geométricos equivalentes sí. No se borran revisiones históricas ni se guardan binarios en Library/Space.
