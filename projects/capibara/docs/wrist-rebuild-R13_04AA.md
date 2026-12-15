# R13.04AA — nueva carcasa de muñeca por perfiles

Se descarta Y/Z como base. AA reconstruye la conectividad completa a partir de 360 perfiles radiales medidos en S a paso 0,15 mm. La envolvente exterior regularizada crece hacia fuera y se mezcla cerca de los dos asientos; el interior se conserva aproximadamente como referencia, salvo el relleno localizado de la depresión. No es un modelo CAD paramétrico totalmente independiente. Los vértices funcionales próximos a la referencia se reproyectan localmente. No se cambia la unión dorada ni el original.

El ensayo local generó 165.692 vértices y 331.384 caras, malla cerrada de una componente y winding coherente. Vistas VTK muestran panel exterior liso y marca superior eliminada; se conserva parte de la textura interior. Las 192 mediciones de primera intersección por asiento tienen diferencias máximas 0,0150/0,0117 mm. En la base inferior se detecta 0,2312 mm: no aprobar impresión. En 48.152 vértices añadidos a más de 0,18 mm del original no se detectaron distancias negativas a los cinco vecinos de cada lado. No certifica toda la superficie, espesor ni ajuste. El ensayo local ejecutó la reconstrucción y las mediciones; los CLI publicados reúnen el método, no se ejecutaron desde un clon ni en Blender.

## Generar y abrir desde Windows

En la raíz del repositorio, después de git pull --ff-only y git lfs pull:

```powershell
py -m pip install numpy scipy vtk scikit-image trimesh
py projects/capibara/tools/build_wrist_R13_04AA.py
```

Genera projects/capibara/generated/R13_04AA/forearm_L_candidate.npz y manifest.json. El directorio debe ser nuevo; no se sobreescriben resultados. En Blender, Scripting > Open > projects/capibara/tools/preview_wrist_R13_04AA.py > Alt+P. Se crean seis escenas con original a la izquierda y nueva carcasa a la derecha; F12 o vista de cámara. El espejo derecho se deriva del izquierdo. El maestro y los NPZ originales permanecen intactos. El candidato binario no se ha subido a Git LFS; se genera localmente en el clon. No almacenar en Library ni Space.

Estado: revisión visual exclusivamente; no exportar para imprimir. Pendiente reconstruir el encastre inferior con equivalencia funcional, limpiar el interior sin invadir el acople, controlar triángulos pequeños y validar Blender, holguras y espesor.
