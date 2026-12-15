# R13.04AE — cara inferior plana

Las capturas AD muestran mejora exterior y estrías en la base. AE parte de AD y regulariza solo la cara inferior amplia alrededor del conector circular y la pestaña rectangular mediante ajuste de planos inclinados. No añade material hacia el acople. Se retiran irregularidades hasta 0,1723 mm; las dos zonas funcionales quedan excluidas del desplazamiento. El resto de la carcasa y el collar AD se conservan.

Ensayo local NumPy/VTK: 9.330 vértices modificados, 19.598 caras afectadas, malla cerrada y orientación coherente. Desviación estándar de las dos zonas muestreadas 0,03206/0,03452 -> 0,000082/0,000144 mm. 672 primeras intersecciones de referencia sin cambios; 3.838 intersecciones desde arriba sin cambios; separación direccional mínima muestreada 5,180 mm (no espesor mínimo certificado). Cero pares de intersección no adyacentes detectados en las caras afectadas (68.220/48.266 comprobaciones antes/después). La reconstrucción local se visualizó con VTK. No se ha ejecutado el script en Blender.

## Abrir
git pull --ff-only. En Blender > Scripting > Open > projects/capibara/tools/preview_wrist_R13_04AE.py > Alt+P. Reutiliza generated/R13_04AD/forearm_L_candidate.npz y su manifest; no reinstalar paquetes ni ejecutar otro constructor si AD ya existe. La escena inicial es R13_04AE_Base; selector de escenas para frontal, tres cuartos, interior y base oblicua. S original a la izquierda y AE a la derecha en cada cámara. No sobrescribe AD ni S.

Pendiente: estrías del propio conector, bordes, interior y chaflanes hard-surface; no se ha corregido la desviación AA/S del encastre. No aprobado para impresión.
