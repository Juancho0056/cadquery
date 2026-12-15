# R13.04AC: frente hard-surface y hombro del anillo

Comparación única con dos objetos del mismo antebrazo izquierdo: referencia fija AA a la izquierda y AC a la derecha. El maestro original y la versión AB permanecen independientes e intactos. AC parte exclusivamente de AA para aislar la modificación exterior; no incorpora la intervención interior AB. El asiento circular y su cara anular hasta radio 4,65 mm se mantienen. Se modelan un plano frontal inclinado, dos chaflanes laterales, una transición anular y pequeñas transiciones de contorno. No se aplica suavizado global. Se redistribuye el material exterior (hasta +0,765 mm / -0,540 mm), sin desplazar las caras internas o la base.

Ensayo local de NumPy/VTK: 28.680 vértices modificados, 58.228 caras afectadas; dispersión de ajuste del plano frontal 0,043225 -> 0,007650 mm en 1.845 rayos. Diferencia de primeras intersecciones interiores 0 mm. 224 rayos por asiento lateral, superior y base (672 en total), 0 mm de diferencia respecto a AA. Malla cerrada, orientación coherente y una componente. Cero intersecciones no adyacentes detectadas sobre las caras afectadas frente a otras caras, 148.239/143.691 pruebas antes/después. No se verifica toda la colisión con otras piezas ni se certifica espesor. La desviación de la base AA respecto a S permanece pendiente. Se conservan pequeñas marcas heredadas del anillo.

## Abrir en Blender
1. Desde el clon actualizado: git pull --ff-only.
2. Blender > Scripting > Open > projects/capibara/tools/preview_wrist_R13_04AC.py > Alt+P.
3. Se crea una escena R13_04AC_Comparacion con dos piezas y cámara frontal. F12 o Layout y orbitar. Los archivos existentes de AA en generated/R13_04AA deben estar presentes; no reinstalar paquetes ni regenerarlos si existen.
4. La variante se genera directamente en Blender con NumPy y BVHTree; el algoritmo se probó localmente con VTK. Los controles de caras y rayos se ejecutan antes de crear la comparación; pueden rechazar diferencias de precisión en Blender. No se ha ejecutado Blender en el entorno de desarrollo. Revisión visual exclusivamente, no impresión. No se publica un nuevo binario ni se usa ChatGPT Library/Space.
