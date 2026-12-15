# R13.08B: compactación reversible de casco y máscara

Los archivos de ajuste R13.08B repetían topología y coordenadas de J4/J3. El constructor verifica SHA-256 del ZIP y del inventario original, igualdad de índices de caras y tamaños, calcula las mismas coordenadas locales float32 que setup_R13_08B.py y almacena solo los vértices con diferencias binarias respecto a la Shape Key previa. No cambia la conectividad, elimina polígonos ni modifica pivotes.

El ensayo local ejecutó compact_head.py sobre el ZIP original: casco 1.957.978 -> 90.296 bytes; máscara 894.494 -> 54.656 bytes. Total 2.852.472 -> 144.952 bytes (94,92 % de reducción del ajuste incremental). Se mantienen 199.328 caras y 99.615 vértices de los dos objetos. Los dos arreglos reconstruidos coinciden byte por byte con las coordenadas de destino en float32. Los archivos previos siguen siendo necesarios; este ahorro no se aplica a todo el casco ni al maestro.

## Reproducción
```bash
python projects/capibara/tools/compact_head.py /ruta/Capibara_R13_04S_Blender_Completo.zip /ruta/head_keys
```

El módulo install_compact_head.py permite aplicar las claves sobre los objetos P01_01 y P01_02 ya construidos por setup_master.py, antes de ejecutar el ajuste R13.08B original. No ejecutar ambos instaladores sobre los mismos objetos. Valida los hashes de las claves anterior y reconstruida, los centros, índices y nombres antes de modificar la escena. No sustituye los informes ni cambia la pose. El cargador no se ha ejecutado en Blender; no borrar los originales hasta comprobar la equivalencia de las mallas evaluadas y la reversibilidad de las claves.

Los informes históricos R13_08B_Report.json y R13_08B_Casco_Report.json señalan cero solapes de vóxeles en los candidatos corregidos con rejilla de 0,2 mm. No son una certificación nueva de holgura, espesores, autointersecciones o montaje. Los alojamientos magnéticos del casco siguen pendientes.

## Estado
Código e informe versionados en GitHub. Los dos binarios locales no están publicados; el maestro no es todavía recuperable íntegramente desde GitHub. No utilizar la biblioteca ni espacios de ChatGPT como almacenamiento. El siguiente incremento debe recuperar el espaldar vigente y resolver la cavidad posterior antes de cerrar la consolidación del torso.
