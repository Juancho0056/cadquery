# HS08b — casco fijo con marco facial
Reemplaza la estética HS08 rechazada: máscara frontal dorada más amplia, dos protecciones de mejilla, visor azul, disco lateral y cúpula roja facetada. Mantener hocico expuesto, montaje vertical y alojamiento magnético original del casco. No modificar cabeza, pechera, dorsal ni pelvis. La apertura de hocico queda abierta abajo; no es máscara cerrada. Sin mecanismos.
## Reproducción
```bash
python -m capibara_ironman.hs08b LOCAL_V7.3mf local_hs08b
python -m capibara_ironman.export_hs08b LOCAL_HS07_Bambu_color.3mf local_hs08b
```
Conservar archivos de referencia localmente, sin publicarlos sin licencia.
## Evidencia local
- STEP reimportado válido, un sólido, 462 caras CAD (384 planas).
- STL y ambos 3MF cerrados, un componente del casco, 4430 triángulos.
- 8189 muestras de encaje vertical: mínimo 0.6282 mm, cero solapamientos detectados. Muestreo no equivale a prueba continua.
- 196 muestras del asiento magnético, cero inconclusas, material residual mínimo 3.225 mm. Diámetro provisional 5.3 mm.
- Objetos 1–11 del montaje HS07 preservados por comparación XML.
- Pintura nativa: 3522 triángulos rojos, 880 dorados, 28 azules. Tres colores independientes, siete en montaje. Bambu Studio no ejecutado.
- Dimensiones 44.5 × 48.9624 × 36.6 mm. Volumen CAD 15264.32 mm³ frente a 8769.94 mm³ de HS08 (aprox. +74%); el incremento de material es una desventaja pendiente de optimización.
- NOT_RUN: CI remoto, regresión completa, colisiones continuas, impresión, fuerza/retención magnética. La aceptación estética sigue pendiente; no es réplica exacta del concepto ni máscara integral.
