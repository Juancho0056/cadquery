# CAD19 / CAD20 — torso mecánico y acople magnético

CAD19 conserva la pechera CAD17, el reactor y la envolvente. Los cuatro chevrones se desplazan sobre el interior de las placas pectorales; el margen mínimo de su proyección al borde es 3,15 mm. Relieve total 1,55 mm desde la base (0,50 mm sobre placa de 1,05 mm). Se conserva el eje de cada imán y el diámetro 6,2 mm/profundidad 2,85 mm. El asiento se acerca 0,10 mm (boca 2,05 → 1,95 mm desde el datum original). La medición local del cuerpo real muestra máximo aproximado 1,7273 mm y holgura axial muestreada aproximada 0,223 mm. Según el convenio de R13.02D, separación nominal seca entre imanes 2,20 → 2,10 mm. No es fuerza medida. El constructor exige una holgura muestreada de al menos 0,20 mm mediante 576 rayos por asiento.

CAD20 reconstruye el espaldar con los perfiles internos medidos de CAD18, nueva silueta continua, yugo superior, alas angulares, placa central con cuatro costillas y cierre inferior. Acentos dorados por material, no piezas sueltas. Mantiene centros/ejes y profundidad de imanes del espaldar, 2,95 mm. No incorpora todavía los encastres de accesorios. La geometría es una interpretación CAD del concepto visual, no una conversión de imagen a malla.

Ensayo local equivalente: pechera 4.208 y espaldar 7.338 triángulos, ambos sólidos válidos y mallas cerradas. Cero solapes muestreados con cuerpo superior y seis piezas principales de brazos; espaldar también con guantes, cinturón y pechera CAD17. Las nuevas carcasas tienen cajas disjuntas en Y. Pechera y espaldar: 320 rayos de asientos/coronas correctos por pieza, con profundidad nominal conservada. La pechera también pasó la revisión del cinturón y 576 rayos de superficie corporal por asiento hasta radio 4,7 mm. CLI completo y Blender pendientes. El espaldar aumenta volumen y necesita optimización antes de imprimir. No se certifica trayectoria, espesores ni retención magnética.

## Visualizar
```powershell
git pull --ff-only
py projects/capibara/tools/build_torso_CAD19.py
py projects/capibara/tools/build_torso_CAD20.py
```
Abrir en Blender `projects/capibara/tools/preview_torso_CAD20.py` y Alt+P. Reutiliza CAD14 generado y maestro hidratado. Escenas Cuerpo_completo, Cuerpo_posterior, Pechera_aislada, Pechera_acople, Espaldar_exterior e interior. Las versiones anteriores y los ocho componentes de brazos quedan intactos. No almacenar binarios en Library/Space. No aprobado para impresión.
