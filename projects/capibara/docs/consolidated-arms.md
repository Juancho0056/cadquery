# Maestro de brazos independiente — candidato R13.04S

La geometría de los ocho brazos activos se consolida en siete archivos NPZ. El antebrazo S derecho es exactamente el reflejo en X del R izquierdo (vértices y orientación de caras comprobados). Cada antebrazo se reconstruye como objeto independiente, con su pivote específico. Las uniones y manos M se consolidan con la forma activa; el candidato no conserva los Shape Keys históricos. La línea base original debe conservarse para revertirlos.

## Ejecución
```bash
python projects/capibara/tools/consolidate_arms.py /ruta/Capibara_R13_04S_Blender_Completo.zip /ruta/arms
blender -b --python projects/capibara/tools/preview_arms.py -- /ruta/arms /ruta/arms-preview.blend
```
El primer comando se ejecutó localmente sobre el ZIP original. El segundo está pendiente: no existe Blender en el entorno actual. El cargador crea una escena separada, no reemplaza el maestro completo. No es un archivo aprobado para impresión.

## Resultado
26.327.835 -> 15.170.397 bytes de NPZ activos (42,38 % de reducción del subconjunto de brazos). Ocho piezas, 2.269.192 caras sin reducir; todas las aristas tienen dos incidencias. Error máximo estático 0,000002790 mm. El resultado no certifica ausencia de autointersecciones ni espesores adecuados.

## Puertas siguientes
- Comparar en Blender las ocho mallas evaluadas del maestro original contra el candidato, las matrices, materiales, alojamientos y guías.
- Integrar el módulo en una copia del ensamblaje completo sin cambiar el cuerpo o la cabeza; verificar equivalencia. No eliminar las dependencias históricas antes de pasar esa prueba.
- Solo después evaluar simplificación por pieza, con tolerancias de distancia y espesores y protección local de imanes. No usar una proporción de decimación indiscriminada.
- Publicar los siete binarios y manifiesto por Git/LFS desde un entorno autenticado. No guardar en biblioteca ni espacios de ChatGPT.
