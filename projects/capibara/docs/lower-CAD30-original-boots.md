# CAD30 — recuperar las dos botas originales

El usuario prefiere la bota original sin pintura frente a la reconstrucción CAD29. Se recuperan las dos mallas originales por SHA-256, cada lado en su propia pose, sin espejar, recortar, alisar ni alterar cavidades, relieves o suelas. Ambas se muestran rojas. Se conserva el cinturón CAD29 con sus nuevas placas doradas, la amarilla, CAD25 y los brazos. La bota simplificada CAD29 permanece disponible como referencia aislada, no se monta.

Ensayo local con las mallas originales: izquierda 230.656 vértices / 461.308 triángulos, derecha 230.670 / 461.336; ambas una componente cerrada y orientada. Exportación/reimportación STL mantiene el número de triángulos y cierre. Rejilla 0,25 mm sin solapes detectados con Body_lower, pie correspondiente y geometría del cinturón CAD28/CAD29; otros vecinos comprobados por cajas disjuntas. El CLI añade todos los vecinos, aletas y tapas. No se ejecutó íntegramente aquí. No se certifica retención, trayectoria de montaje, espesor mínimo o impresión. Se conserva deliberadamente la densidad original; no STEP. Los refuerzos magnéticos del cinturón y el acople amarillo siguen pendientes.

## Visualizar
`git pull --ff-only`; `py projects/capibara/tools/build_lower_assembly_CAD30.py`. Requiere CAD29 generado y maestro hidratado. Abrir `projects/capibara/tools/preview_torso_CAD30.py` en Blender y Alt+P. Escenas Aletas_montadas, Botas_montadas, Botas_inferior, Bota_L_aislada, Bota_R_aislada y Bota_CAD29_descartada. El constructor copia los originales exactos y exporta STL localmente; no Library/Space.
