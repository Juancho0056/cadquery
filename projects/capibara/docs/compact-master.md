# Compactación del maestro R13.04S

## Estado
Candidato generado localmente y validado fuera de Blender. No sustituye aún el maestro ni autoriza impresión. GitHub conserva el procedimiento y el informe; los binarios no están publicados. No utilizar ChatGPT Library o Space como persistencia.

## Decisión de arquitectura
La cadena setup_R13_04S.py -> R -> P -> M -> L -> 08B -> setup_master.py requiere revisiones históricas, inventario original y hashes de integración. No eliminar esas dependencias simplemente por su nombre. Se conserva el cuerpo original, todas las referencias del inventario y las geometrías protegidas. El análisis estático conserva referencias por nombre en Python/JSON y familias dinámicas conocidas, pero no equivale a ejecutar Blender.

La conversión de cinco NPZ usa float32/int32 sin eliminar triángulos. Se limita a reemplazos de coordenadas absolutas y excluye archivos cuyo hash original aparece en la documentación. La conversión exige desplazamiento máximo de 0,00001 mm, conectividad idéntica, ausencia de nuevas caras degeneradas o invertidas entre las originalmente no degeneradas y tolerancia de volumen. El archivo original no se altera.

## Reproducir
Con Python 3.11+, NumPy y el ZIP original previamente verificado:
```bash
python projects/capibara/tools/compact_master.py /ruta/Capibara_R13_04S_Blender_Completo.zip /ruta/R13_04S_compact_candidate.zip
```
El candidato contiene 249 archivos de origen y un manifiesto propio. El verificador de la línea base original y su importador siguen siendo independientes y no deben utilizarse para validar/importar este candidato como si fuera el original.

## Resultados
261.276.518 -> 139.462.726 bytes ZIP (46,63 % de ahorro).
296.129.168 -> 168.908.094 bytes de datos fuente descomprimidos (42,96 %).
74 referencias protegidas verificadas; 33 scripts compilan.
Error máximo de coordenadas: 0,000004262 mm.
No hay decimación ni garantía de ajuste físico.

## Puertas pendientes
1. Importar y preservar en Git/LFS la línea base original, sin sobrescribir las geometrías protegidas.
2. Ejecutar la reconstrucción original y la candidata desde directorios independientes en Blender; comprobar escenas, matrices, colecciones, partes y modificadores.
3. Publicar la candidata en Git/LFS solo tras aceptar la equivalencia, con manifiesto distinto.
4. Consolidar las revisiones encadenadas en un maestro editable y evaluar simplificación de mallas por pieza, con tolerancias de superficie, bordes magnéticos y espesores, antes de eliminar históricos del árbol activo.
5. Generar 3MF bajo demanda desde la versión aprobada.

El objetivo de 20–40 MB sigue siendo una hipótesis de diseño. No es una reducción conseguida ni se acepta sacrificar encastres para cumplirlo.
