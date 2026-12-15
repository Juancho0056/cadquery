# R13.04AB — panel interior superior

Las capturas del usuario confirman la mejora exterior de AA y muestran las estrías en el interior y la base. Los ensayos de suavizado general de baja y alta intensidad no produjeron mejora visual suficiente y se descartaron. AB reconstruye únicamente el panel interior superior por ajuste de plano sobre 2.501 rayos, recortando irregularidades hacia -X (fuera del espacio de acople); no añade material dentro de la cavidad. Conserva el exterior de AA y no altera los asientos ni la base. La fórmula tiene transición local y no aplica Solidify ni remallado.

Ensayo local VTK: dispersión de residuales 0,04203 -> 0,00486 mm, 3.664 vértices modificados, desplazamiento máximo 0,199 mm, superficie exterior medida sin desplazamiento, separación direccional mínima de primeras intersecciones 6,349 mm en los rayos examinados. Malla cerrada, una componente, cero pares de intersección no adyacente detectados entre las caras afectadas y otras caras (27.234/14.539 comprobaciones antes/después). No certifica espesor mínimo, colisiones completas ni impresión. La mejora es local; el resto del interior y la base siguen pendientes.

## Visualizar
En el clon actualizado, abrir directamente en Blender Scripting:
`projects/capibara/tools/preview_wrist_R13_04AB.py`, Alt+P.
Reutiliza `generated/R13_04AA/forearm_L_candidate.npz` y su manifest existente. No necesita reinstalar paquetes ni volver a generar AA si los archivos ya existen. El script calcula el ajuste con NumPy y BVHTree de Blender, verifica hashes, orientación y rayos, y crea ocho escenas independientes AA/AB. Empieza por R13_04AB_L_Panel_interno. F12 para render, selector de escenas para cambiar vista. La variante no sustituye al maestro ni a AA. El prototipo VTK se ejecutó localmente; el script Blender no se ha ejecutado aquí.

No se publica un binario AB: se genera desde el código versionado sobre el AA local. No se usa ChatGPT Library/Space. Revisión visual, no impresión.
