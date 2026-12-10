# Capibara Iron Man — proyecto Hard Surface

Estado: fundación documental; implementación CAD y pruebas pendientes (NOT_RUN).
Rama: feature/capibara-ironman-hard-surface.
Base: feature/bootstrap-foundation. No modificar módulos ni pruebas del brazo.

## ADR-001: reconstrucción paramétrica de la armadura
Usar CadQuery/OpenCascade para sólidos B-Rep, perfiles poligonales, extrusiones, lofts, biseles selectivos y operaciones booleanas reales. La malla del capibara es referencia dimensional, no superficie exterior de la armadura. El casco Master Chief aportado es referencia de calidad visual, no fuente de geometría para copiar. No reutilizar la V9 como sólido de producción: contiene paneles superpuestos sin unión booleana comprobada.

## Restricciones de diseño
- Mantener geometría del torso restaurado (sin perforaciones externas); aprovechar las cavidades magnéticas originales.
- Preservar la carcasa pélvica V5 como referencia de encaje aprobada. Si se reconstruye, comparar contra V5 y no cambiar interfaces sin justificación.
- Dorsal: usar V7 como referencia de interfaz y altura; conservar abertura de placa hexagonal, unión borde con borde con pelvis y posiciones magnéticas. Reconstruir exterior desde perfiles; dos placas grandes elevadas, dos laterales, hombros con ranuras, columna central roja y biseles definidos. No convertir paneles en piezas independientes por defecto: relieves pintables, un sólido por componente.
- Casco: estudiar geometría de cabeza y cavidades existentes; definir continuidad con cuello dorsal antes de cerrar dimensiones. Botas: dos piezas con estética de armadura, no zapatos casuales. Cualquier componente frontal adicional queda sujeto a definición de interfaz y alcance.
- PETG, Bambu Lab A1 Combo, boquilla 0.4 mm. Evitar paredes y salientes frágiles. Dimensiones en mm. Holguras e imanes parametrizados; 6.8 mm x 2.25 mm de alojamiento es hipótesis previa, no medida confirmada del imán.
- El repositorio es público: no subir archivos originales de terceros, derivados que requieran permiso, ni capturas sin revisar licencia y atribución. Usar referencias locales ignoradas por Git y documentar procedencia/hash.

## Arquitectura prevista
```
src/capibara_ironman/
  config.py
  references.py
  geometry/
    shell.py
    panels.py
    magnets.py
  parts/
    dorsal.py
    pelvis.py
    helmet.py
    boots.py
  assembly.py
  export.py
tests/capibara_ironman/
docs/capibara_ironman/
```
Separar coordenadas de ensamblaje de orientación de impresión; STEP para CAD, STL y 3MF para fabricación, y renders sólidos reales sin aristas de triangulación. Controlar versiones de parámetros y hashes de entradas/exportaciones.

## Iteraciones y gates
1. Referencias y coordenadas: medir torso, cabeza, pies, interfaces pélvicas y cavidades internas; inventario de licencia. Gate: unidades, ejes, tolerancias y posiciones medidos.
2. Dorsal Hard Surface: carcasa con perfiles, cavidad ajustada y booleanas de paneles; alojamientos alineados. Gate: un sólido válido, caras planas verificadas, huecos abiertos, espesor residual comprobado, sin intersecciones no previstas, render posterior/lateral/3-4.
3. Pelvis: mantener V5 hasta demostrar equivalencia de interfaces; reconstruir solo lo necesario para el acabado coherente.
4. Casco: cavidad de cabeza, orejas, anclajes existentes y continuidad cuello. Definir si requiere máscara separada únicamente por necesidad de montaje.
5. Botas izquierda/derecha: encaje de pies, placas angulares y tolerancia de movimiento/montaje.
6. Ensamblaje y fabricación: comprobar interferencias, secuencia real de montaje/desmontaje, exportaciones, perfiles y prueba física de encaje y fuerza magnética.

## QA
Pruebas de validez B-Rep, número de sólidos, caras planas, continuidad, espesores locales, holguras, cavidades magnéticas, intersecciones, simetría y exportación/reimportación. Registrar PASS/FAIL/NOT_RUN con commit y evidencia. Las pruebas CAD no certifican resistencia ni fuerza magnética. Para objetos manipulados por niños, evitar imanes accesibles o desprendibles y no tratarlos como juguetes sin validación de seguridad.

## Estado de ejecución
- Rama y documento inicial: creados.
- Referencias en el repositorio: no incorporadas, licencia pendiente.
- Generadores CAD, CI y pruebas físicas: NOT_RUN.
