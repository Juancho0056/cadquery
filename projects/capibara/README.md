# Capibara — maestro Blender versionado

**Estado de migración: PENDIENTE de importar los 460 archivos.** Este commit inicial no contiene la geometría completa ni certifica la impresión.

Rama dedicada derivada de `8622e11c70c52be96b2855299bcf9eebf90a5c1b` (feature/modular-magnetic-armor-hollow). La base recuperada es R13.04S, no la R13.04T. El archivo de entrada se verificó mediante CRC, recuento y SHA-256. No incluye un .blend nativo: el maestro se reconstruye con Python/NPZ en Blender. Su layout original se conserva dentro de `master/` porque los scripts usan rutas relativas.

## Importación reproducible

Desde un clon autenticado, con Python 3.11+ y Git LFS instalados:

```bash
git fetch origin
git switch --track origin/feature/capibara-blender-master
python projects/capibara/tools/import_master.py /ruta/Capibara_R13_04S_Blender_Completo.zip --verify-only
python projects/capibara/tools/import_master.py /ruta/Capibara_R13_04S_Blender_Completo.zip --push
```

Si la rama local ya existe, usar `git switch feature/capibara-blender-master` y actualizar mediante fast-forward. El importador conserva rutas, comprueba SHA-256 por archivo, rechaza conflictos, verifica los punteros Git LFS y publica solo al usar --push. Confirmar cuota LFS antes de la transferencia. Tras publicar, un clon limpio con `git lfs pull` debe recuperar los 460 archivos y permitir ejecutar `master/setup_R13_04S.py` en Blender; esa prueba todavía no se ha realizado.

## Restricciones de diseño
- No cambiar postura aprobada de hombreras ni cavidades magnéticas sin evidencia.
- Corregir zonas delgadas y cortes residuales, preservando ajuste y modularidad.
- R13.04S es revisión visual; no imprimir como definitiva.
- Los ZIP y 3MF son entregables trazables a commits; el repositorio debe ser la fuente de verdad tras completar y verificar la carga.

## Verificación independiente del ZIP

Después de publicar, ejecutar desde un clon limpio de la rama:

```bash
git lfs pull
python projects/capibara/tools/verify_master.py
```

La verificación exige el inventario exacto de 460 archivos, todos versionados, con sus contenidos reales hidratados (no solo punteros LFS). El inventario tiene una huella SHA-256 fija derivada del ZIP original. La validación local de este control detectó tanto una modificación de un byte como un archivo ausente. No sustituye la prueba en Blender.

**Política de persistencia:** solo GitHub y Git LFS como almacenamiento permanente. No usar la biblioteca ni espacios de ChatGPT para guardar el maestro. El ZIP local se usa únicamente como entrada de migración. Si el push falla después del commit, revisar el error y reintentar `git push origin feature/capibara-blender-master` desde el mismo clon.
