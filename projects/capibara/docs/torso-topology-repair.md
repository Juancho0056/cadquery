# Torso: reparación combinatoria conservadora

El ensayo local detectó 82 vértices singulares de la pechera R13.02D, 12 de la pieza amarilla R12C20C y 68 del espaldar de referencia R12C20B. Todos tenían aristas con exactamente dos incidencias y orientación coherente. Separar los abanicos independientes conserva las coordenadas de todos los triángulos y el orden de caras/esquinas. Se conservan los índices originales de vértices y se añaden duplicados únicamente donde se requieren.

Pechera: 51.532 -> 51.614 vértices, 103.224 caras sin cambios, Euler -80 -> 2, una componente. Los dos grupos de alojamientos (384 vértices cada uno) y los grupos del hexágono (882 y 139) no contienen vértices duplicados por la reparación. Normales por esquina y grupos originales pueden conservarse sin modificar. Los informes originales indican 47 y 24 rayos con cruces adicionales, y fondos axiales mínimos de 1,317507 y 1,303811 mm; no se corrigieron esos defectos físicos.

Amarilla: 797 -> 810 vértices, 1.616 caras sin cambios, Euler -11 -> 2. La cavidad deformada sigue igual. No se modifica la posición del imán ni se certifica el diámetro. Separar abanicos deja posiciones coincidentes, por lo que la reparación no garantiza ausencia de autointersecciones o contacto singular geométrico.

Espaldar: R12C20B experimentalmente pasa de 17.402 a 17.470 vértices y Euler -66 a 2. No se promueve esta referencia: R13.03A falta en el ZIP y no se encontró por nombre en las tres ramas anteriores de capibara. La revisión actualizada sigue pendiente.

## Reproducir
```bash
python projects/capibara/tools/repair_torso.py /ruta/Capibara_R13_04S_Blender_Completo.zip /ruta/torso_candidate
```
Python 3.11+, NumPy, SciPy. Los hashes de los arreglos reparados se fijan en el constructor. El CLI empaqueta la función probada localmente; falta ejecutar el CLI completo de forma independiente. No reemplazar archivos en el maestro histórico: el instalador anterior comprueba SHA-256, recuentos y metadatos del original. Se requiere una revisión nueva del instalador tras verificar sólidos, espesor, ajuste y mallas evaluadas en Blender.

Solo GitHub se utiliza como almacenamiento persistente; los binarios originales y candidatos siguen pendientes de carga. El parche reproducible no sustituye al original.
