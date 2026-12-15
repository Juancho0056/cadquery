# Compactación del cuerpo y auditoría de casco/torso

## Resultados estáticos
13 objetos, 349.184 vértices y 687.938 polígonos conservados. De 34.300.343 bytes OBJ a 7.645.927 bytes NPZ (77,71 %). Los índices y límites de polígonos son exactos. Se detectaron polígonos no triangulares y se conservan mediante índices planos y offsets; no se triangula ni suelda. La conversión conserva exactamente la representación float32 que utiliza Blender para sus vértices. Error máximo frente al OBJ float64: 0,000002458 mm.

Se ejecutó el constructor fuera de Blender sobre el ZIP original y se verificó la lectura de las 13 geometrías. El cargador de vista previa reutiliza los constructores, drivers y Shape Keys del cuerpo original. Su ejecución dentro de Blender todavía está pendiente. No modifica el maestro ni certifica impresión.

## Ejecución
```bash
python projects/capibara/tools/compact_body.py /ruta/Capibara_R13_04S_Blender_Completo.zip /ruta/body_assets
blender -b --factory-startup --python-exit-code 1 --python projects/capibara/tools/preview_body.py -- /ruta/master_original /ruta/body_assets /ruta/body_preview.blend
```

El segundo comando requiere scripts y metadatos del maestro original. El cargador sustituye solo el lector OBJ. Antes de integrar, comparar mallas, grupos, normales, matrices y controles en Blender. Conservar los originales y hashes hasta que pase la equivalencia.

## Hallazgo de integridad del maestro
- Casco/máscara R13.08B: Shape Keys relativas a R12C19J4/J3; no consolidar a ciegas.
- Pechera R13.02D: conserva grupos, normales personalizadas y alojamientos; su informe señala cruces adicionales heredados.
- Espaldar: `setup_R13_06B_integracion.py` renombra P03_02 como `Espaldar_R12C20B_REFERENCIA_NO_R13_03A` y declara que falta la malla R13.03A. El ZIP R13.04S no contiene archivos de esa revisión. No presentar la referencia como espaldar definitivo.
- Pieza amarilla: el mismo script declara cavidad deformada y R13.07 pendiente.

El candidato no reemplaza el conjunto completo. Los binarios siguen sin estar publicados en Git LFS. GitHub es el único almacenamiento persistente previsto, no la biblioteca de ChatGPT.
